# -*- coding: utf-8 -*-
"""Two `/api/analyze` requests for one Model-1-required IP-3 text (IP3L09) on 127.0.0.1:8000 (diagnosis helper)."""
import http.cookiejar
import json
import urllib.error
import urllib.request

TEXT = ("Cho hình chóp P.EFGH có đáy EFGH là hình vuông cạnh 2a, mặt bên PEF là tam giác đều và nằm trong mặt phẳng "
        "vuông góc với đáy (EFGH). Tính thể tích khối chóp P.EFGH.")
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
for _ in range(2):
    req = urllib.request.Request("http://127.0.0.1:8000/api/analyze", headers={"Content-Type": "application/json"},
                                 data=json.dumps({"input": {"type": "text", "content": TEXT}}).encode())
    try:
        print("status", op.open(req, timeout=200).status)
    except urllib.error.HTTPError as e:
        print("status", e.code)
