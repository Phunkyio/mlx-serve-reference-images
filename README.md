# MLX-Serve Reference Images

Two Python scripts that add a reference image field for MiniMax H3-Image to
[MLX-Serve](https://github.com/ddalcu/mlx-serve)'s web page.

MLX-Serve's server accepts reference images for this model, but its web page shows only a prompt box.

This project is not affiliated with MLX-Serve or MiniMax.

**Status:** tested with MLX-Serve 26.12.6 on macOS 27.2, with the page open in Microsoft Edge on Windows 11.

## Features

- Add up to 16 images to a MiniMax H3-Image prompt.
- Click an image to insert the name the model expects, such as `<Picture 1>`.
- See the model's size presets and its fixed six steps.

## Requirements

- Python 3.9 or newer, with no extra packages. The Python in Apple's Command Line Tools works.
- MLX-Serve with MiniMax H3-Image

## Choosing a script

| | `serve_page.py` | `make_page.py` |
|---|---|---|
| Runs on | The Mac that runs MLX-Serve | The computer that opens the page |
| Result | A second address with the changed page | An HTML file |
| Has to keep running | Yes | No |
| After an MLX-Serve update | Picks up the new page by itself | Has to be run again |

Neither one changes MLX-Serve.

## Usage

### On the server

```sh
python3 serve_page.py
```

Then open `http://127.0.0.1:11235` on the Mac. The script accepts connections only from the Mac itself. To open the page
on another computer, use an SSH tunnel:

```sh
ssh -L 11235:127.0.0.1:11235 your-mac
```

| Option | Default | Use |
|---|---|---|
| `--server` | `http://127.0.0.1:11234` | MLX-Serve's address |
| `--port` | `11235` | The port to listen on |

### As a file

```sh
python make_page.py
```

Then open `MLX-Serve-Studio.html` in a browser.

| Option | Default | Use |
|---|---|---|
| `--server` | `http://127.0.0.1:11234` | MLX-Serve's address, as seen from this computer |
| `--output` | `MLX-Serve-Studio.html` | The file to write |

### Making an image

1. Go to **Image Generation** and choose MiniMax H3-Image.
2. Add images under **Source image(s)**.
3. Name them in the prompt, for example: `Put the lamp from <Picture 1> on the desk in <Picture 2>.`

## How it works

The web page picks which image settings to show from a built-in list of model families, and MiniMax H3-Image isn't on
it. Both scripts make the same changes, from `page_patch.py`:

1. Add the model to the list.
2. Raise the limit of four images to 16 for this model.
3. Insert `<Picture 1>` instead of `image 1` when an image is clicked.
4. Change the page's title.

`make_page.py` also sets the server's address, because a page opened from a file can't detect it.

`serve_page.py` passes every other request on to MLX-Serve unchanged and keeps no record of them.

The scripts look for exact pieces of the page's code. If one is missing or appears more than once, `make_page.py` writes
nothing, and `serve_page.py` serves the original page.

## Tests

```sh
python -m unittest discover tests
```

The tests use a stand-in for MLX-Serve.

## Limits

- More images take longer. Sixteen take several minutes on an M5 Max.
- The changes match the page's minified code, so an MLX-Serve update can break them.
- Each address, and the HTML file, keeps its own chats and image library in the browser.
- References work for images only, not for video.

## License

[MIT](LICENSE)
