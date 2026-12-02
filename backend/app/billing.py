import base64, os, re
from datetime import datetime
from uuid import uuid4
import httpx
from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/billing", tags=["billing"])
PACKAGES = {
    "starter": {"amount_kes": 100, "credits": 10, "label": "Starter"},
    "creator": {"amount_kes": 250, "credits": 30, "label": "Creator"},
    "studio": {"amount_kes": 500, "credits": 70, "label": "Studio"},
}

def config():
    url=os.getenv("SUPABASE_URL","").rstrip("/")
    key=os.getenv("SUPABASE_SERVICE_ROLE_KEY","")
    if not url or not key:
        raise HTTPException(503,"Billing backend is not configured.")
    return url,key

def sb_headers(key, prefer=None):
    h={"apikey":key,"Authorization":"Bearer "+key,"Content-Type":"application/json"}
    if prefer: h["Prefer"]=prefer
    return h

async def current_user(authorization: str | None):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401,"Sign in to continue.")
    url,key=config()
    token=authorization.split(" ",1)[1]
    async with httpx.AsyncClient(timeout=15) as c:
        r=await c.get(url+"/auth/v1/user",headers={"apikey":key,"Authorization":"Bearer "+token})
    if r.status_code != 200: raise HTTPException(401,"Session is invalid or expired.")
    return r.json()

async def sb_request(method,path,key,**kwargs):
    url,_=config()
    async with httpx.AsyncClient(timeout=20) as c:
        r=await c.request(method,url+"/rest/v1/"+path,headers=sb_headers(key,kwargs.pop("prefer",None)),**kwargs)
    if r.status_code >= 400:
        raise HTTPException(502,"Billing database request failed.")
    return r.json() if r.content else None

class CheckoutRequest(BaseModel):
    package_code: str
    phone_number: str = Field(min_length=9,max_length=13)

def normalize_phone(value):
    digits=re.sub(r"\D","",value)
    if digits.startswith("0") and len(digits)==10: digits="254"+digits[1:]
    elif digits.startswith("7") or digits.startswith("1"):
        if len(digits)==9: digits="254"+digits
    if not re.fullmatch(r"254[17]\d{8}",digits):
        raise HTTPException(422,"Enter a valid Kenyan mobile number, e.g. 0712345678.")
    return digits

def daraja_base():
    return "https://api.safaricom.co.ke" if os.getenv("DARAJA_ENV","sandbox").lower()=="production" else "https://sandbox.safaricom.co.ke"

async def daraja_token():
    ck=os.getenv("DARAJA_CONSUMER_KEY",""); cs=os.getenv("DARAJA_CONSUMER_SECRET","")
    if not ck or not cs: raise HTTPException(503,"Daraja credentials are not configured.")
    async with httpx.AsyncClient(timeout=20) as c:
        r=await c.get(daraja_base()+"/oauth/v1/generate?grant_type=client_credentials",auth=(ck,cs))
    if r.status_code>=400: raise HTTPException(502,"Could not authenticate with M-Pesa.")
    return r.json()["access_token"]

@router.get("/packages")
async def packages():
    return {"currency":"KES","packages":[{"code":k,**v} for k,v in PACKAGES.items()]}

@router.get("/me")
async def billing_me(authorization: str | None = Header(default=None)):
    user=await current_user(authorization); url,key=config()
    wallet=await sb_request("GET","credit_wallets?select=balance&user_id=eq."+user["id"],key)
    orders=await sb_request("GET","payment_orders?select=id,package_code,amount_kes,credits,status,mpesa_receipt,created_at&user_id=eq."+user["id"]+"&order=created_at.desc&limit=20",key)
    return {"balance":wallet[0]["balance"] if wallet else 0,"orders":orders or []}

@router.post("/mpesa/stk-push")
async def stk_push(body: CheckoutRequest, authorization: str | None = Header(default=None)):
    user=await current_user(authorization); url,key=config()
    if body.package_code not in PACKAGES: raise HTTPException(422,"Unknown credit package.")
    package=PACKAGES[body.package_code]; phone=normalize_phone(body.phone_number)
    shortcode=os.getenv("DARAJA_SHORTCODE",""); passkey=os.getenv("DARAJA_PASSKEY","")
    callback=os.getenv("DARAJA_CALLBACK_URL","")
    if not shortcode or not passkey or not callback.startswith("https://"):
        raise HTTPException(503,"Configure shortcode, passkey and public HTTPS callback URL.")
    order_id=str(uuid4())
    order={"id":order_id,"user_id":user["id"],"package_code":body.package_code,
           "amount_kes":package["amount_kes"],"credits":package["credits"],
           "phone_number":phone,"status":"initiated"}
    await sb_request("POST","payment_orders",key,json=order,prefer="return=minimal")
    timestamp=datetime.now().strftime("%Y%m%d%H%M%S")
    password=base64.b64encode((shortcode+passkey+timestamp).encode()).decode()
    payload={"BusinessShortCode":shortcode,"Password":password,"Timestamp":timestamp,
      "TransactionType":os.getenv("DARAJA_TRANSACTION_TYPE","CustomerPayBillOnline"),
      "Amount":package["amount_kes"],"PartyA":phone,"PartyB":shortcode,"PhoneNumber":phone,
      "CallBackURL":callback,"AccountReference":"ACEHAIR","TransactionDesc":package["label"]+" credits"}
    token=await daraja_token()
    async with httpx.AsyncClient(timeout=30) as c:
        r=await c.post(daraja_base()+"/mpesa/stkpush/v1/processrequest",json=payload,
                       headers={"Authorization":"Bearer "+token})
    data=r.json()
    if r.status_code>=400 or str(data.get("ResponseCode",""))!="0":
        await sb_request("PATCH","payment_orders?id=eq."+order_id,key,json={"status":"failed","result_description":data.get("errorMessage","STK push rejected")},prefer="return=minimal")
        raise HTTPException(502,data.get("errorMessage","M-Pesa rejected the STK request."))
    checkout=data.get("CheckoutRequestID")
    await sb_request("PATCH","payment_orders?id=eq."+order_id,key,
       json={"status":"pending","merchant_request_id":data.get("MerchantRequestID"),"checkout_request_id":checkout},prefer="return=minimal")
    return {"order_id":order_id,"checkout_request_id":checkout,"status":"pending",
            "message":"STK prompt sent. Credits are added only after M-Pesa confirms payment."}

@router.post("/mpesa/callback")
async def mpesa_callback(request: Request):
    # Public callback: correlate by unguessable CheckoutRequestID and validate amount against our server-side order.
    try:
        payload=(await request.json())["Body"]["stkCallback"]
        checkout=payload["CheckoutRequestID"]; result_code=str(payload["ResultCode"])
        metadata={x["Name"]:x.get("Value") for x in payload.get("CallbackMetadata",{}).get("Item",[])}
    except Exception:
        return {"ResultCode":0,"ResultDesc":"Accepted"}
    url,key=config()
    rows=await sb_request("GET","payment_orders?select=id,amount_kes,status&checkout_request_id=eq."+checkout,key)
    if not rows: return {"ResultCode":0,"ResultDesc":"Unknown checkout"}
    receipt=str(metadata.get("MpesaReceiptNumber","")) if metadata.get("MpesaReceiptNumber") else None
    amount=metadata.get("Amount")
    if result_code=="0" and (receipt is None or amount is None or int(float(amount))!=int(rows[0]["amount_kes"])):
        return {"ResultCode":0,"ResultDesc":"Payment details did not match order"}
    async with httpx.AsyncClient(timeout=20) as c:
        r=await c.post(url+"/rest/v1/rpc/apply_mpesa_payment",headers=sb_headers(key),
          json={"p_checkout_request_id":checkout,"p_receipt":receipt,
                "p_result_code":result_code,"p_result_description":payload.get("ResultDesc","")})
    if r.status_code>=400: raise HTTPException(500,"Could not settle payment callback.")
    return {"ResultCode":0,"ResultDesc":"Accepted"}
