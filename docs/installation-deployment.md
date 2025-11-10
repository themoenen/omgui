<sub>[home](../#readme) / [docs](../#documentation) / Installation & Deployment</sub>

# OMGUI - Installation & Deployment

> [!TIP]  
> _**Recommended:** create a virtual environment_
>
> ```shell
> python -m venv .venv
> ```
>
> ```shell
> source .venv/bin/activate
> ```

### Full Install (recommended)

This installs additional dependencies that are required for the [molviz] and [chartviz] sub-modules to work.

```shell
pip install omgui[viz]
```

### Basic Install

```shell
pip install omgui
```

<br>

## Deployment

### Using Docker or Podman (recommended)

This is the recommended way to deploy OMGUI, as the [Dockerfile](../Dockerfile) takes care of some complexity.

> **Note:** To use Podman, simply replace `docker` with `podman` in the commands below

```shell
docker build -t <YOUR_DOCKERHUB_USERNAME>/omgui:latest .
```

<details markdown>
<summary>Publishing the container on Docker</summary>
<br>

> ***Important:*** If you're building from a Apple Silicon device and you will deploy your image on a web server:
> 
> ```shell
> docker buildx create --use
> ```
> 
> ```shell
> docker buildx build --platform linux/amd64 -t <YOUR_DOCKERHUB_USERNAME>/omgui:latest .
> ```

```shell
docker login
```

```shell
docker push <YOUR_DOCKERHUB_USERNAME>/omgui:latest
```

</details>

<details markdown>
<summary>Running the container locally<br></summary>

To map the service to another port, use `-p 8024:<OTHER_PORT>`

```shell
docker run -p 8024:8024 <YOUR_DOCKERHUB_USERNAME>/omgui:latest
```

</details>





<br>

### Manual Deploy

1. install dependencies:

    ```shell
    pip install -r requirements.txt
    ```

2. Install the system requirements for the [chartviz] sub-module to work:

    ```shell
    apt-get update && apt-get install -y \
        libnss3 \
        libatk-bridge2.0-0 \
        libcups2 \
        libxcomposite1 \
        libxdamage1 \
        libxfixes3 \
        libxrandr2 \
        libgbm1 \
        libxkbcommon0 \
        libpango-1.0-0 \
        libcairo2 \
        libasound2
    ```

3. Install chromium so Plotly can export charts as SVG or PNG:

    ```shell
    plotly_get_chrome
    ```

4. Ensure the frontend code is installed.  
   This is only needed when you run your server for the first time.

    ```python
    from omgui.util import gui_install
    gui_install.ensure()
    ```

    Or as a pre-deploy command:

    ```shell
    python -c "from omgui.util import gui_install; gui_install.ensure()"
    ```

5. Launch the server

    ```python
    import uvicorn
    uvicorn.run("omgui.main:app", host="127.0.0.1", port=8024)
    ```

    Or as a deploy command:

    ```shell
    python -c "import uvicorn; uvicorn.run('omgui.main:app', host='127.0.0.1', port=8024)"
    ```

[molviz]: molviz.md
[chartviz]: chartviz.md
