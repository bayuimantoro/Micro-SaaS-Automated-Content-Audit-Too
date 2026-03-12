from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from scraper import run_audit
import os

app = FastAPI(title="YOU - Micro-SaaS Web Audit")

# Bikin folder templates kalau belum ada, ini wajib buat Jinja2
if not os.path.exists('templates'):
    os.makedirs('templates')

templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "result": None})

@app.post("/audit", response_class=HTMLResponse)
async def do_audit(request: Request, url: str = Form(...)):
    # Tambahin HTTP kalau user malas ngetik
    if not url.startswith("http"):
        url = "https://" + url
    
    audit_data = run_audit(url)
    return templates.TemplateResponse("index.html", {"request": request, "result": audit_data})

@app.post("/export-pdf", response_class=HTMLResponse)
async def export_pdf(request: Request, url: str = Form(...), score: str = Form(...), title: str = Form(...)):
    # Render template report.html dan lempar datanya biar gak ghosting
    return templates.TemplateResponse("report.html", {
        "request": request,
        "url": url,
        "score": score,
        "title": title
    })