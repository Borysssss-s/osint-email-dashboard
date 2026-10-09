import httpx

URL = "http://127.0.0.1:8000/api/v1/stream"

with httpx.stream("GET", URL, timeout=None) as response:
    print(f"HTTP {response.status_code}", flush=True)
    for line in response.iter_lines():
        if line:
            print(line, flush=True)