import os
import tkinter as tk
from tkinter import scrolledtext, ttk
from pathlib import Path
from dotenv import load_dotenv
from voice_listener import BackendAssistantClient, DesktopVoiceListener, MicrophoneAccessError
from wake_word import WakeWordDetector, WakeWordError

# Load Backend/.env if available for shared API URL or custom wake-word overrides
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_ENV = ROOT_DIR / "Backend" / ".env"
if BACKEND_ENV.exists():
    load_dotenv(BACKEND_ENV)


STATUS_COLORS = {
    "stopped": "#64748b",
    "listening": "#22d3ee",
    "recording": "#f43f5e",
    "processing": "#a78bfa",
    "speaking": "#34d399",
}


class DesktopAssistantApp:
    """Tkinter GUI for the standalone CampusAI Desktop Wake-Word Assistant."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("CampusAI — Desktop Voice Assistant")
        self.root.geometry("560x540")
        self.root.configure(bg="#090d16")
        self.root.resizable(True, True)

        wake_word = os.getenv("WAKE_WORD_NAME", "Hey ARC").strip() or "Hey ARC"
        custom_model = os.getenv("WAKE_WORD_MODEL_PATH", "").strip()
        if not custom_model and wake_word.casefold() == "hey arc":
            custom_model = str(Path(__file__).resolve().parent / "models" / "hey_arc.onnx")
        backend_url = os.getenv("ASSISTANT_BACKEND_URL", "http://127.0.0.1:8000/api")
        auto_listen = os.getenv("ASSISTANT_AUTO_LISTEN", "true").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }

        self.detector = WakeWordDetector(
            wake_word=wake_word,
            custom_model_path=custom_model,
            threshold=float(os.getenv("WAKE_WORD_THRESHOLD", "0.5")),
        )
        self.client = BackendAssistantClient(base_url=backend_url)
        self.language_var = tk.StringVar(value="auto")

        self.listener = DesktopVoiceListener(
            detector=self.detector,
            client=self.client,
            on_status=lambda state, msg: self.root.after(0, self._update_status, state, msg),
            on_result=lambda data: self.root.after(0, self._display_result, data),
            on_error=lambda err: self.root.after(0, self._display_error, err),
            get_language=lambda: self.language_var.get(),
        )

        self._build_ui(wake_word, auto_listen)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        if auto_listen:
            self.root.after(500, self._start_listening)

    def _build_ui(self, wake_word: str, auto_listen: bool) -> None:
        header = tk.Frame(self.root, bg="#101626", padx=16, pady=12)
        header.pack(fill=tk.X)

        tk.Label(
            header,
            text="CampusAI Desktop Voice Assistant",
            font=("Segoe UI", 13, "bold"),
            fg="#f8fafc",
            bg="#101626",
        ).pack(anchor="w")
        tk.Label(
            header,
            text=f'Wake word: "{wake_word}" • Audio stays local until wake word triggers',
            font=("Segoe UI", 9),
            fg="#94a3b8",
            bg="#101626",
        ).pack(anchor="w", pady=(2, 0))

        # Visible Listening Indicator Bar
        status_frame = tk.Frame(self.root, bg="#0f172a", padx=16, pady=10)
        status_frame.pack(fill=tk.X, padx=14, pady=(12, 8))

        self.indicator_canvas = tk.Canvas(
            status_frame, width=16, height=16, bg="#0f172a", highlightthickness=0
        )
        self.indicator_canvas.pack(side=tk.LEFT, padx=(0, 8))
        self.indicator_dot = self.indicator_canvas.create_oval(2, 2, 14, 14, fill="#64748b", outline="")

        self.status_label = tk.Label(
            status_frame,
            text="Stopped (Microphone Off)",
            font=("Segoe UI", 10, "bold"),
            fg="#e2e8f0",
            bg="#0f172a",
        )
        self.status_label.pack(side=tk.LEFT)

        # Controls Row
        controls = tk.Frame(self.root, bg="#090d16", padx=14)
        controls.pack(fill=tk.X, pady=(4, 10))

        self.start_btn = tk.Button(
            controls,
            text="Start Listening",
            command=self._start_listening,
            bg="#6366f1",
            fg="#ffffff",
            activebackground="#4f46e5",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=6,
            cursor="hand2",
        )
        self.start_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.stop_btn = tk.Button(
            controls,
            text="Stop Listening",
            command=self._stop_listening,
            bg="#1e293b",
            fg="#cbd5e1",
            activebackground="#334155",
            activeforeground="#ffffff",
            relief=tk.FLAT,
            font=("Segoe UI", 10),
            padx=14,
            pady=6,
            state=tk.DISABLED,
            cursor="hand2",
        )
        self.stop_btn.pack(side=tk.LEFT)

        lang_frame = tk.Frame(controls, bg="#090d16")
        lang_frame.pack(side=tk.RIGHT)
        tk.Label(lang_frame, text="Language:", fg="#94a3b8", bg="#090d16", font=("Segoe UI", 9)).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        lang_combo = ttk.Combobox(
            lang_frame,
            textvariable=self.language_var,
            values=["auto", "en", "hi", "kn"],
            state="readonly",
            width=8,
        )
        lang_combo.pack(side=tk.LEFT)

        # Conversation Log
        self.log_box = scrolledtext.ScrolledText(
            self.root,
            wrap=tk.WORD,
            bg="#101626",
            fg="#e2e8f0",
            insertbackground="#e2e8f0",
            font=("Segoe UI", 10),
            relief=tk.FLAT,
            padx=12,
            pady=10,
        )
        self.log_box.pack(fill=tk.BOTH, expand=True, padx=14, pady=(0, 14))
        self.log_box.insert(
            tk.END,
            (
                "Listening will start automatically when this window opens.\n\n"
                if auto_listen
                else 'Click "Start Listening" to grant microphone access and wait for the wake word.\n\n'
            ),
        )
        self.log_box.configure(state=tk.DISABLED)

    def _append_log(self, text: str) -> None:
        self.log_box.configure(state=tk.NORMAL)
        self.log_box.insert(tk.END, text + "\n")
        self.log_box.see(tk.END)
        self.log_box.configure(state=tk.DISABLED)

    def _update_status(self, state: str, message: str) -> None:
        color = STATUS_COLORS.get(state, "#64748b")
        self.indicator_canvas.itemconfig(self.indicator_dot, fill=color)
        self.status_label.configure(text=message)
        if state == "stopped":
            self.start_btn.configure(state=tk.NORMAL)
            self.stop_btn.configure(state=tk.DISABLED)
        else:
            self.start_btn.configure(state=tk.DISABLED)
            self.stop_btn.configure(state=tk.NORMAL)

    def _start_listening(self) -> None:
        try:
            self._update_status("processing", "Initializing microphone & wake-word model...")
            self.root.update_idletasks()
            self.listener.start()
        except (MicrophoneAccessError, WakeWordError) as exc:
            self._update_status("stopped", "Stopped (Setup Error)")
            self._append_log(f"[Setup Error] {exc}\n")

    def _stop_listening(self) -> None:
        self.listener.stop()

    def _display_result(self, data: dict) -> None:
        transcript = data.get("transcript", "")
        reply = data.get("reply", "")
        lang = data.get("language", "en")
        sources = data.get("sources") or []

        self._append_log(f"You ({lang}): {transcript}")
        self._append_log(f"CampusAI: {reply}")
        if sources:
            src_lines = [f"  - {s.get('title')} ({s.get('url') or s.get('category')})" for s in sources[:4]]
            self._append_log("Sources:\n" + "\n".join(src_lines))
        self._append_log("-" * 48)

    def _display_error(self, error_msg: str) -> None:
        self._append_log(f"[Error] {error_msg}\n")

    def _on_close(self) -> None:
        self.listener.stop()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    DesktopAssistantApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
