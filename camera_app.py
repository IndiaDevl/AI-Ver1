import argparse
import base64
import json
import tkinter as tk
import threading
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

import cv2
from PIL import Image, ImageTk


class CameraApp:
    def __init__(
        self,
        root: tk.Tk,
        camera_index: int,
        ollama_url: str,
        ollama_model: str,
    ) -> None:
        self.root = root
        self.camera_index = camera_index
        self.ollama_url = ollama_url
        self.ollama_model = ollama_model
        self.capture: cv2.VideoCapture | None = None
        self.photo: ImageTk.PhotoImage | None = None
        self.running = False
        self.analyzing = False

        root.title("Python Camera")
        root.geometry("920x760")
        root.protocol("WM_DELETE_WINDOW", self.close)

        self.preview = tk.Label(root, bg="black")
        self.preview.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 5))

        controls = tk.Frame(root)
        controls.pack(pady=(0, 5))

        self.start_button = tk.Button(
            controls, text="Start Camera", width=15, command=self.start_camera
        )
        self.start_button.pack(side=tk.LEFT, padx=5)

        self.stop_button = tk.Button(
            controls,
            text="Stop Camera",
            width=15,
            command=self.stop_camera,
            state=tk.DISABLED,
        )
        self.stop_button.pack(side=tk.LEFT, padx=5)

        self.snapshot_button = tk.Button(
            controls,
            text="Take Snapshot",
            width=15,
            command=self.take_snapshot,
            state=tk.DISABLED,
        )
        self.snapshot_button.pack(side=tk.LEFT, padx=5)

        self.analyze_button = tk.Button(
            controls,
            text="Analyze Camera",
            width=15,
            command=self.analyze_camera,
            state=tk.DISABLED,
        )
        self.analyze_button.pack(side=tk.LEFT, padx=5)

        self.status = tk.StringVar(value="Camera stopped")
        tk.Label(root, textvariable=self.status).pack(pady=(0, 10))

        prompt_frame = tk.Frame(root)
        prompt_frame.pack(fill=tk.X, padx=10)
        tk.Label(prompt_frame, text="Ask about the camera image:").pack(anchor=tk.W)
        self.prompt = tk.Entry(prompt_frame)
        self.prompt.pack(fill=tk.X, pady=(3, 8))
        self.prompt.insert(0, "What am I looking at?")

        answer_frame = tk.Frame(root)
        answer_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        tk.Label(answer_frame, text="AI answer:").pack(anchor=tk.W)
        self.answer = tk.Text(answer_frame, height=8, wrap=tk.WORD)
        self.answer.pack(fill=tk.BOTH, expand=True)

    def start_camera(self) -> None:
        if self.running:
            return

        capture = cv2.VideoCapture(self.camera_index)
        if not capture.isOpened():
            capture.release()
            messagebox.showerror(
                "Camera Error",
                f"Could not open camera {self.camera_index}. "
                "Check that it is connected and not used by another app.",
            )
            return

        self.capture = capture
        self.running = True
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.snapshot_button.config(state=tk.NORMAL)
        self.analyze_button.config(state=tk.NORMAL)
        self.status.set("Camera running")
        self.update_frame()

    def update_frame(self) -> None:
        if not self.running or self.capture is None:
            return

        success, frame = self.capture.read()
        if not success:
            self.status.set("Could not read a camera frame")
            self.stop_camera()
            return

        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(frame)
        image.thumbnail((740, 500))
        self.photo = ImageTk.PhotoImage(image=image)
        self.preview.config(image=self.photo)
        self.root.after(15, self.update_frame)

    def take_snapshot(self) -> None:
        if not self.running or self.capture is None:
            return

        success, frame = self.capture.read()
        if not success:
            messagebox.showerror("Snapshot Error", "Could not capture a frame.")
            return

        output_dir = Path.home() / "Pictures" / "CameraSnapshots"
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            messagebox.showerror("Snapshot Error", f"Could not create folder: {error}")
            return

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        output_path = output_dir / f"camera_{timestamp}.jpg"
        if not cv2.imwrite(str(output_path), frame):
            messagebox.showerror("Snapshot Error", "Could not save the snapshot.")
            return

        self.status.set(f"Snapshot saved: {output_path}")

    def analyze_camera(self) -> None:
        if not self.running or self.capture is None or self.analyzing:
            return

        success, frame = self.capture.read()
        if not success:
            messagebox.showerror("Analysis Error", "Could not capture a frame.")
            return

        prompt = self.prompt.get().strip()
        if not prompt:
            messagebox.showerror("Analysis Error", "Enter a question first.")
            return

        height, width = frame.shape[:2]
        scale = min(384 / width, 384 / height, 1.0)
        if scale < 1.0:
            frame = cv2.resize(
                frame,
                (int(width * scale), int(height * scale)),
                interpolation=cv2.INTER_AREA,
            )

        success, encoded_frame = cv2.imencode(
            ".jpg",
            frame,
            [cv2.IMWRITE_JPEG_QUALITY, 85],
        )
        if not success:
            messagebox.showerror("Analysis Error", "Could not encode the image.")
            return

        encoded_frame = encoded_frame.tobytes()
        image_base64 = base64.b64encode(encoded_frame).decode("ascii")
        self.analyzing = True
        self.analyze_button.config(state=tk.DISABLED)
        self.answer.delete("1.0", tk.END)
        self.answer.insert("1.0", "Analyzing the camera image...")
        self.status.set("Asking local Ollama...")

        threading.Thread(
            target=self._ask_ollama,
            args=(prompt, image_base64),
            daemon=True,
        ).start()

    def _ask_ollama(self, prompt: str, image_base64: str) -> None:
        request_data = json.dumps(
            {
                "model": self.ollama_model,
                "stream": False,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt,
                        "images": [image_base64],
                    }
                ],
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            self.ollama_url,
            data=request_data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                result = json.loads(response.read().decode("utf-8"))
            answer = result["message"]["content"].strip()
        except urllib.error.HTTPError as error:
            answer = f"Ollama HTTP error {error.code}: {error.read().decode('utf-8')}"
        except urllib.error.URLError as error:
            answer = (
                "Ollama is not running or is not installed.\n\n"
                "1. Install Ollama from https://ollama.com/download\n"
                "2. Run: ollama pull moondream\n"
                "3. Run: ollama serve\n"
                "4. Try Analyze Camera again.\n\n"
                f"Connection error: {error.reason}"
            )
        except TimeoutError:
            answer = (
                "Ollama took too long to analyze the image.\n\n"
                "Wait for Ollama to finish loading the moondream model, then "
                "try Analyze Camera again."
            )
        except (json.JSONDecodeError, KeyError, TypeError) as error:
            answer = f"Ollama returned an unexpected response: {error}"

        self.root.after(0, self._show_analysis_result, answer)

    def _show_analysis_result(self, answer: str) -> None:
        self.analyzing = False
        self.answer.delete("1.0", tk.END)
        self.answer.insert("1.0", answer)
        self.status.set("Analysis complete")
        if self.running:
            self.analyze_button.config(state=tk.NORMAL)

    def stop_camera(self) -> None:
        self.running = False
        if self.capture is not None:
            self.capture.release()
            self.capture = None

        self.preview.config(image="")
        self.photo = None
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.snapshot_button.config(state=tk.DISABLED)
        self.analyze_button.config(state=tk.DISABLED)
        self.status.set("Camera stopped")

    def close(self) -> None:
        self.stop_camera()
        self.root.destroy()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Open a camera app with local Ollama image analysis"
    )
    parser.add_argument(
        "--camera",
        type=int,
        default=0,
        help="Camera index to open (default: 0)",
    )
    parser.add_argument(
        "--model",
        default="moondream",
        help="Ollama vision model (default: moondream)",
    )
    parser.add_argument(
        "--ollama-url",
        default="http://127.0.0.1:11434/api/chat",
        help="Ollama chat API URL",
    )
    args = parser.parse_args()

    root = tk.Tk()
    CameraApp(root, args.camera, args.ollama_url, args.model)
    root.mainloop()


if __name__ == "__main__":
    main()
