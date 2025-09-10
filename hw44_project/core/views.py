
import hashlib, json, time
from datetime import datetime
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.core.cache import cache
from django.views.decorators.cache import cache_page
from django.utils.http import http_date

def home(request):
    return render(request, 'home.html')

# Server-side caching (Redis), via cache_page decorator (5 min)
@cache_page(60 * 5)
def expensive(request):
    # имитация тяжёлого расчёта
    time.sleep(2)
    value = {
        "computed_at": datetime.utcnow().isoformat() + "Z",
        "result": sum(i*i for i in range(100000)),
    }
    return render(request, 'expensive.html', {"value": value})

# Client-side caching: set Cache-Control + ETag for JSON API
def api_time(request):
    payload = {"server_time": datetime.utcnow().isoformat() + "Z"}
    body = json.dumps(payload, ensure_ascii=False)
    etag = hashlib.md5(body.encode("utf-8")).hexdigest()

    # Handle If-None-Match for 304
    if_none_match = request.headers.get("If-None-Match")
    if if_none_match == etag:
        resp = HttpResponse(status=304)
    else:
        resp = HttpResponse(body, content_type="application/json")
        resp["ETag"] = etag

    # Client caching headers (1 minute)
    resp["Cache-Control"] = "public, max-age=60, s-maxage=60"
    resp["Last-Modified"] = http_date()
    return resp

# Example endpoint with "no-store" (to contrast)
def no_cache(request):
    resp = HttpResponse("Always fresh")
    resp["Cache-Control"] = "no-store"
    return resp

# Service Worker (client caching shell-style). Serves static JS.
def sw(request):
    js = '''
    const CACHE_NAME = 'hw44-cache-v1';
    const URLS = ['/', '/expensive/', '/api/time/'];

    self.addEventListener('install', event => {
      event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.addAll(URLS)));
      self.skipWaiting();
    });

    self.addEventListener('activate', event => {
      event.waitUntil(
        caches.keys().then(keys => Promise.all(keys.map(k => k !== CACHE_NAME && caches.delete(k))))
      );
      self.clients.claim();
    });

    self.addEventListener('fetch', event => {
      const { request } = event;
      // Network-first for API, cache-first for pages
      if (request.url.includes('/api/')) {
        event.respondWith(
          fetch(request).then(resp => {
            const copy = resp.clone();
            caches.open(CACHE_NAME).then(cache => cache.put(request, copy));
            return resp;
          }).catch(() => caches.match(request))
        );
      } else {
        event.respondWith(
          caches.match(request).then(cached => cached || fetch(request))
        );
      }
    });
    '''
    resp = HttpResponse(js, content_type="application/javascript")
    # Tell browser not to cache the worker itself
    resp["Cache-Control"] = "no-cache"
    return resp
