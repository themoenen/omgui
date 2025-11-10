# pylint: disable=missing-function-docstring

"""
Reverse-proxy server to demonstrate base_path proxy routing of the GUI.

About:
    You may not always have the ability to provide access to another port,
    eg. when hosting this as part of a web service. In this case, you can set
    a BASE_PATH environment variable, and this will be used to proxy requests.

    Please note that you'll need to use handle_slash_redirects in your proxy
    implementation to ensure that slash-redirects are handled correctly.

Basic Example:
    Let's say your web app is hosted at example.com, and the GUI is hosted
    on port 8024. Then you can set your base_path to 'omgui/' and proxy all
    requests to example.com/omgui/ to port 8024.

Dynamic Example:
    In some cases, your app may want to access multiple OMGUI services with
    isolated context, for example if you host a number of Jupyter Notebooks.
    In this case, you can dynamically set the BASE_PATH to include the port you
    want to access. This approach is used by this example proxy server.

Instructions:
    1. Set the BASE_PATH environment variable to `proxy/8024/`:
    2. Start your OMGUI server (runs on port 8024 by default):

        python -c "import omgui; omgui.configure(base_path='/proxy/8024'); omgui.launch()"

    3. Start this proxy server in a separate terminal:

        uvicorn omgui.dev.proxy_server:proxy_app --port 9000

    4. Access the proxied GUI at http://localhost:9000/proxy/8024
"""

# Std
import os

# 3rd party
import httpx
from fastapi import FastAPI, Request
from starlette.responses import StreamingResponse

# OMGUI
from omgui.util.proxy import handle_slash_redirects

proxy_app = FastAPI()
methods = ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"]


@proxy_app.api_route("/proxy/{port}/{path:path}", methods=methods)
async def catch_all(request: Request, port: int, path: str):
    base_path = f"/proxy/{port}/"
    url = f"http://127.0.0.1:{port}/{path}"

    # Include query parameters if they exist
    if request.url.query:
        url += f"?{request.url.query}"

    async with httpx.AsyncClient() as client:
        # Use a dictionary to get the request body, which will be None for GET/HEAD
        body = await request.body() or None

        proxy_response = await client.request(
            method=request.method,
            url=url,
            headers=request.headers,
            content=body,
        )

    # Rewrite Location header for redirects
    proxy_response_headers = handle_slash_redirects(request, proxy_response.headers, base_path)

    return StreamingResponse(
        proxy_response.aiter_bytes(),
        status_code=proxy_response.status_code,
        headers=proxy_response_headers,
    )
