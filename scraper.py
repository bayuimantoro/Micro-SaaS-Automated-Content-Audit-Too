import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

def get_image_size(url, headers):
    try:
        head_res = requests.head(url, headers=headers, timeout=3, allow_redirects=True)
        if 'content-length' in head_res.headers:
            return int(head_res.headers['content-length'])
        
        range_headers = headers.copy()
        range_headers['Range'] = 'bytes=0-512000' 
        get_res = requests.get(url, headers=range_headers, timeout=3, stream=True)
        
        if get_res.status_code == 206:
            cr = get_res.headers.get('Content-Range')
            if cr and '/' in cr:
                return int(cr.split('/')[-1])
            return len(get_res.content)
        elif get_res.status_code == 200:
            return len(get_res.content)
        return 0
    except:
        return -1

def run_audit(url: str):
    result = {
        "url": url,
        "status_code": None,
        "title": None,
        "meta_description": None,
        "images": [],
        "seo_score": 50,          # Sub-score SEO (Max 50)
        "performance_score": 50,  # Sub-score Speed (Max 50)
        "health_score": 100
    }
    
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        response = requests.get(url, headers=headers, timeout=10)
        result["status_code"] = response.status_code
        
        if response.status_code == 404 or response.status_code >= 500:
            result["health_score"] = 0
            result["seo_score"] = 0
            result["performance_score"] = 0
            return result

        soup = BeautifulSoup(response.text, 'html.parser')
        
        # SEO Audit
        title_tag = soup.find('title')
        result["title"] = title_tag.text.strip() if title_tag else "Missing"
        if result["title"] == "Missing": 
            result["seo_score"] -= 25

        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.has_attr('content'):
            result["meta_description"] = meta_desc['content'].strip()
        else:
            result["meta_description"] = "Missing"
            result["seo_score"] -= 25

        # Performance (Image) Audit
        img_tags = soup.find_all('img')
        for img in img_tags[:15]:
            img_url = img.get('src')
            if not img_url or img_url.startswith('data:'):
                continue
            
            full_img_url = urljoin(url, img_url)
            size_bytes = get_image_size(full_img_url, headers)
            
            if size_bytes == -1:
                status = "Gagal"
                size_kb = 0
                result["performance_score"] -= 4 # Penalti berat kalau gagal
            else:
                size_kb = size_bytes / 1024
                status = "Aman" if size_kb < 500 else "Besar"
                if status == "Besar": result["performance_score"] -= 5
            
            result["images"].append({
                "url": full_img_url, 
                "size_kb": round(size_kb, 2) if size_kb > 0 else "-", 
                "status": status
            })
        
        # Hitung skor akhir & cegah nilai minus
        result["seo_score"] = max(0, result["seo_score"])
        result["performance_score"] = max(0, result["performance_score"])
        result["health_score"] = result["seo_score"] + result["performance_score"]
        
        # Kalkulasi persentase buat Progress Bar di UI
        result["seo_percent"] = int((result["seo_score"] / 50) * 100)
        result["perf_percent"] = int((result["performance_score"] / 50) * 100)

        return result

    except Exception as e:
        result["status_code"] = "Error"
        result["health_score"] = 0
        result["error"] = str(e)
        return result