import io, os
from typing import Annotated
import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from PIL import Image, UnidentifiedImageError
app=FastAPI(title="AceHair Studio API",version="0.1.0")
origins=[x.strip() for x in os.getenv("CORS_ORIGINS","http://localhost:5173").split(",") if x.strip()]
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["*"])
MAX_BYTES=int(os.getenv("MAX_UPLOAD_MB","10"))*1024*1024
MODEL=os.getenv("IMAGE_MODEL","gpt-image-1")
@app.get("/api/health")
async def health(): return {"status":"ok","ai_enabled":bool(os.getenv("OPENAI_API_KEY")),"provider":"openai" if os.getenv("OPENAI_API_KEY") else "demo"}
@app.post("/api/generate")
async def generate(image:Annotated[UploadFile,File()],style:Annotated[str,Form()] = "low taper fade",length:Annotated[str,Form()] = "Medium",fade:Annotated[str,Form()] = "Low",texture:Annotated[str,Form()] = "Natural coils",hairline:Annotated[str,Form()] = "Natural",facial_hair:Annotated[str,Form()] = "Keep natural",hair_color:Annotated[str,Form()] = "Natural"):
 key=os.getenv("OPENAI_API_KEY")
 if not key: return JSONResponse({"demo":True,"message":"Provider is not configured; no transformation was performed."},status_code=503)
 raw=await image.read()
 if len(raw)>MAX_BYTES: raise HTTPException(413,f"Image exceeds {MAX_BYTES//(1024*1024)} MB limit.")
 try:
  img=Image.open(io.BytesIO(raw));img.verify();img=Image.open(io.BytesIO(raw))
  if img.format not in ("JPEG","PNG","WEBP"): raise HTTPException(415,"Only JPEG, PNG and WebP images are supported.")
  if img.width<256 or img.height<256: raise HTTPException(422,"Please upload a photo at least 256 x 256 pixels.")
 except UnidentifiedImageError: raise HTTPException(415,"The uploaded file is not a valid image.")
 except OSError: raise HTTPException(415,"The uploaded image could not be decoded.")
 prompt=("Edit only the hairstyle in this portrait. Preserve the person's exact identity, facial geometry, eyes, nose, mouth, expression, skin tone, age appearance, ears, pose, clothing, lighting and background. Preserve natural hair texture and realistic hairline. Create a photorealistic barber-quality hairstyle: "+style+". Top length: "+length+". Fade: "+fade+". Texture: "+texture+". Hairline: "+hairline+". Facial hair: "+facial_hair+". Hair color: "+hair_color+". Do not beautify, reshape, retouch or alter facial features. Keep realistic individual hair strands.")
 mime=image.content_type or "image/jpeg";filename={"image/jpeg":"portrait.jpg","image/png":"portrait.png","image/webp":"portrait.webp"}.get(mime,"portrait.jpg")
 try:
  async with httpx.AsyncClient(timeout=180) as client:
   response=await client.post("https://api.openai.com/v1/images/edits",headers={"Authorization":"Bearer "+key},data={"model":MODEL,"prompt":prompt,"size":"1024x1024","n":"1"},files={"image":(filename,raw,mime)})
  if response.status_code>=400: raise HTTPException(502,response.json().get("error",{}).get("message","Image provider request failed."))
  payload=response.json();encoded=payload["data"][0].get("b64_json")
  if not encoded: raise HTTPException(502,"Image provider returned no image data.")
  return {"image_url":"data:image/png;base64,"+encoded,"provider":"openai","model":MODEL}
 except httpx.TimeoutException: raise HTTPException(504,"Image generation timed out. Please retry.")
 except httpx.HTTPError: raise HTTPException(502,"Could not reach the image provider.")
