<sub>[home](../#readme) / [docs](../#documentation) / chartviz</sub>

# OMGUI - `molviz` - Molecule Visualization

![chartviz sub-module](https://img.shields.io/badge/sub--module-omgui.molviz-yellow?style=flat-square)

The `molviz` sub-module lets you visualize molecules on the fly, in 2D and 3D, either as SVG or PNG.

> [!IMPORTANT]
> The [chartviz](chartviz) & molviz sub-modules require additional dependencies:
>
> ```shell
> pip install omgui[viz]
> ```

![Molecule visualization with omgui.molviz](assets/mol-example-quercetin--2d.svg)

<br>

## Visualizing Molecules

If you want to understand how to manually compose a molviz url, jump to [Demo Interface](#demo-interface) below.

### Tl;dr

```python
from omgui import molviz

url_2d = molviz.d2("CCO", highlight="CO", output='url')
url_3d = molviz.d3("CCO", highlight="CO", output='url')

svg_2d = molviz.d2("CCO", highlight="CO")
png_2d = molviz.d2("CCO", highlight="CO", output='png')

svg_3d = molviz.d3("CCO", width=300, height=200)
svg_3d_angled = molviz.d3("CCO", d3_rot_x=1, d3_rot_y=1.5, d3_rot_z=2)
svg_3d_random_angle = molviz.d3("CCO", d3_rot_random=True)

```

<br>

### Available Parameters

```python
molviz.d2("<SMILES>", <param>=<val>, <param>=<val>)
```

| Parameter     | Type  | Default        | Description                                                                                                                                              |
| :------------ | :---- | :------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------- |
| highlight     | str   | None           | A SMARTS substructure.                                                                                                                                   |
| width         | int   | 600            | Image width in pixels.                                                                                                                                   |
| height        | int   | 450            | Image height in pixels.                                                                                                                                  |
| png           | bool  | False          | Returns a PNG image instead of an SVG, when `url` is False.                                                                                              |
| url           | bool  | False          | Return a URL string instead of the image.                                                                                                                |
| return_data   | bool  | False          | _[ NOTEBOOKS ONLY ]_ Return image data instead of displaying it, when `url` is False.<br>See [Jupyter Notebook](#jupyter-notebook) below for an example. |
|               |       |                |                                                                                                                                                          |
| d3_style      | enum  | BALL_AND_STICK | Choose from `BALL_AND_STICK`, `SPACEFILLING`, `TUBE` or `WIREFRAME`                                                                                      |
| d3_look       | enum  | CARTOON        | Choose from `CARTOON` or `GLOSSY`                                                                                                                        |
| d3_rot_random | bool  | False          | Whether the 3D molecule should be randomly rotated around the axes that don't have a rotation value set.                                                 |
| d3_rot_x      | float | None           | Custom rotation around the x-axis.                                                                                                                       |
| d3_rot_y      | float | None           | Custom rotation around the y-axis.                                                                                                                       |
| d3_rot_z      | float | None           | Custom rotation around the z-axis.                                                                                                                       |

<br>

### Direct Rendering

You don't need to use the `molviz` library to generate a visualization URL.  
You can simply launch the server and compose your own URLs: `/viz/mol/<SMILES>?option=value`

```python
import omgui

omgui.launch() # Launch the server in the background
```

```text
http://localhost:8024/viz/mol/CCO
```

<br>

### Jupyter Notebook

When used in a Jupyter Notebook, molecules will be visualized inline.

<kbd><img src="assets/molviz-notebook.png" width="411" height="259"/></kbd>

If you want to capture the image data instead, you can set the `data` parameter to True.  
This way you can store the image data for later display.

```python
from omgui import molviz
from IPython.display import Image, SVG, display

svg_data = molviz.d2("CCO", return_data=True)
png_data = molviz.d2("CCO", return_data=True, output='png')

display(SVG(svg_data))
display(Image(png_data))
```

<br>

## Demo Interface

Use the demo interface to experiment and learn how to manually compose your URL.

http://localhost:8024/viz/mol

![chartviz demo UI](assets/molviz-demo-ui.png)

<br>

## Deployment

Because the chart visualization depends on some system requirements for the PNG/SVG output to work, it's recommended to deploy it using Docker or Podman, as the [Dockerfile](Dockerfile) takes care of installing these dependencies. See `apt-get` and `plotly_get_chrome`.

<br>

## Examples

![Example molecules: argipressin 2D](assets/mol-example-argipressin--2d.svg)
![Example molecules: argipressin 3D](assets/mol-example-argipressin--3d.svg)
![Example molecules: quercetin 2D](assets/mol-example-quercetin--2d.svg)
![Example molecules: quercetin 3D](assets/mol-example-quercetin--3d.svg)
![Example molecules: vitamin B6 2D](assets/mol-example-vitamin-b6--2d.svg)
![Example molecules: vitamin B6 3D](assets/mol-example-vitamin-b6--3d.svg)
