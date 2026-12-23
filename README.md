# Python Camera App

A small desktop application that opens a webcam, saves snapshots, and uses a local
Ollama vision model to answer questions about the current camera image.

## Setup

```powershell
cd C:\Users\Public\vscode\AI\Camera
python -m pip install -r requirements.txt
```

Install Ollama from <https://ollama.com/download> and download a vision model:

```powershell
ollama pull moondream
```

Start Ollama in a separate terminal:

```powershell
ollama serve
```

## Run

### Easy local launch

Double-click `run_camera.bat`.

### Terminal launch

```powershell
python camera_app.py
```

Start the camera, type a question such as "What am I looking at?", and click
**Analyze Camera**. The analysis runs locally through Ollama.

If the app says Ollama is not running:

1. Install Ollama from <https://ollama.com/download>.
2. Open a terminal and run `ollama pull moondream`.
3. Open another terminal and run `ollama serve`.
4. Keep Ollama running, then click **Analyze Camera** again.

If the default camera is not the one you want, choose another camera index:

```powershell
python camera_app.py --camera 1
```

To use another Ollama vision model:

```powershell
python camera_app.py --model moondream
```

Snapshots are saved in `Pictures\CameraSnapshots` inside your user folder.
