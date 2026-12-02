-- AceHair Studio Sprint 4: wallet, immutable ledger and idempotent M-Pesa orders.
create extension if not exists pgcrypto;

create table if not exists public.credit_wallets (
  user_id uuid primary key references auth.users(id) on delete cascade,
  balance integer not null default 0 check (balance >= 0),
  updated_at timestamptz not null default now()
);
create table if not exists public.credit_ledger (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  delta integer not null check (delta <> 0),
  event_type text not null check (event_type in ('purchase','generation_reserve','generation_refund','admin_adjustment')),
  reference_id text not null,
  created_at timestamptz not null default now(),
  unique(event_type, reference_id)
);
create index if not exists credit_ledger_user_created_idx on public.credit_ledger(user_id, created_at desc);

create table if not exists public.payment_orders (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  package_code text not null check (package_code in ('starter','creator','studio')),
  amount_kes integer not null check (amount_kes > 0),
  credits integer not null check (credits > 0),
  phone_number text not null,
  status text not null default 'initiated' check (status in ('initiated','pending','paid','failed')),
  merchant_request_id text,
  checkout_request_id text unique,
  mpesa_receipt text unique,
  result_code text,
  result_description text,
  created_at timestamptz not null default now(),
  paid_at timestamptz
);
create index if not exists payment_orders_user_created_idx on public.payment_orders(user_id, created_at desc);

alter table public.credit_wallets enable row level security;
alter table public.credit_ledger enable row level security;
alter table public.payment_orders enable row level security;
drop policy if exists "wallet owner read" on public.credit_wallets;
create policy "wallet owner read" on public.credit_wallets for select to authenticated using (auth.uid() = user_id);
drop policy if exists "ledger owner read" on public.credit_ledger;
create policy "ledger owner read" on public.credit_ledger for select to authenticated using (auth.uid() = user_id);
drop policy if exists "orders owner read" on public.payment_orders;
create policy "orders owner read" on public.payment_orders for select to authenticated using (auth.uid() = user_id);
-- No client insert/update/delete policies: only the backend service role may mutate wallet, ledger or payment orders.

create or replace function public.reserve_generation_credit(p_user_id uuid, p_reference_id text)
returns integer language plpgsql security definer set search_path = public as $$
declare new_balance integer;
begin
  insert into public.credit_wallets(user_id,balance) values(p_user_id,0) on conflict(user_id) do nothing;
  if exists(select 1 from public.credit_ledger where event_type='generation_reserve' and reference_id=p_reference_id) then
    select balance into new_balance from public.credit_wallets where user_id=p_user_id;
    return new_balance;
  end if;
  update public.credit_wallets set balance=balance-1,updated_at=now()
   where user_id=p_user_id and balance >= 1 returning balance into new_balance;
  if new_balance is null then raise exception 'INSUFFICIENT_CREDITS'; end if;
  insert into public.credit_ledger(user_id,delta,event_type,reference_id)
   values(p_user_id,-1,'generation_reserve',p_reference_id);
  return new_balance;
end $$;

create or replace function public.refund_generation_credit(p_user_id uuid, p_reference_id text)
returns integer language plpgsql security definer set search_path = public as $$
declare new_balance integer;
begin
  if exists(select 1 from public.credit_ledger where event_type='generation_refund' and reference_id=p_reference_id) then
    select balance into new_balance from public.credit_wallets where user_id=p_user_id;
    return new_balance;
  end if;
  if not exists(select 1 from public.credit_ledger where event_type='generation_reserve' and reference_id=p_reference_id and user_id=p_user_id) then
    raise exception 'RESERVATION_NOT_FOUND';
  end if;
  update public.credit_wallets set balance=balance+1,updated_at=now()
   where user_id=p_user_id returning balance into new_balance;
  insert into public.credit_ledger(user_id,delta,event_type,reference_id)
   values(p_user_id,1,'generation_refund',p_reference_id);
  return new_balance;
end $$;

create or replace function public.apply_mpesa_payment(p_checkout_request_id text, p_receipt text, p_result_code text, p_result_description text)
returns boolean language plpgsql security definer set search_path = public as $$
declare ord public.payment_orders%rowtype;
begin
  select * into ord from public.payment_orders where checkout_request_id=p_checkout_request_id for update;
  if not found then return false; end if;
  if ord.status='paid' then return true; end if;
  if p_result_code <> '0' then
    update public.payment_orders set status='failed',result_code=p_result_code,result_description=p_result_description
     where id=ord.id and status <> 'paid';
    return true;
  end if;
  if p_receipt is null or length(trim(p_receipt)) < 5 then return false; end if;
  update public.payment_orders set status='paid',mpesa_receipt=p_receipt,result_code=p_result_code,
    result_description=p_result_description,paid_at=now() where id=ord.id and status <> 'paid';
  if not exists(select 1 from public.credit_ledger where event_type='purchase' and reference_id=ord.id::text) then
    insert into public.credit_wallets(user_id,balance) values(ord.user_id,ord.credits)
      on conflict(user_id) do update set balance=public.credit_wallets.balance+excluded.balance,updated_at=now();
    insert into public.credit_ledger(user_id,delta,event_type,reference_id)
      values(ord.user_id,ord.credits,'purchase',ord.id::text);
  end if;
  return true;
end $$;

revoke all on function public.reserve_generation_credit(uuid,text) from public, anon, authenticated;
revoke all on function public.refund_generation_credit(uuid,text) from public, anon, authenticated;
revoke all on function public.apply_mpesa_payment(text,text,text,text) from public, anon, authenticated;
grant execute on function public.reserve_generation_credit(uuid,text) to service_role;
grant execute on function public.refund_generation_credit(uuid,text) to service_role;
grant execute on function public.apply_mpesa_payment(text,text,text,text) to service_role;
