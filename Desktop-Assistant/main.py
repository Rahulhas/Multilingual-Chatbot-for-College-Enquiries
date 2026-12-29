import os
import tkinter as tk
from tkinter import scrolledtext, ttk, messagebox
from pathlib import Path
from voice_listener import BackendAssistantClient, DesktopVoiceListener, MicrophoneAccessError
from wake_word import WakeWordDetector, WakeWordError
from app.application import load_application_environment
from app.assistant_controller import AssistantController
from app.conversation_manager import ConversationManager
from app.state_manager import AssistantStateManager
from config.settings import AssistantSettings
from backend.authentication_service import DesktopAuthenticationService, AuthenticationError
from backend.history_service import HistoryService
from online_research.browser_controller import open_chrome_search

# Load Backend/.env if available for shared API URL or custom wake-word overrides
ROOT_DIR = Path(__file__).resolve().parent.parent
load_application_environment()


STATUS_COLORS = {
    "initializing": "#64748b",
    "ready": "#34d399",
    "stopped": "#64748b",
    "listening": "#22d3ee",
    "wake_detected": "#fb7185",
    "recording": "#f43f5e",
    "processing": "#a78bfa",
    "searching": "#38bdf8",
    "speaking": "#34d399",
    "paused": "#f59e0b",
    "error": "#ef4444",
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
        self.settings = AssistantSettings.load()
        auto_listen = self.settings.automatic_listening

        self.detector = WakeWordDetector(
            wake_word=wake_word,
            custom_model_path=custom_model,
            threshold=float(self.settings.wake_word_threshold),
        )
        self.auth = DesktopAuthenticationService(backend_url)
        existing_user = self.auth.load_existing_session()
        self.client = BackendAssistantClient(
            base_url=backend_url,
            access_token=self.auth.access_token,
        )
        self.history = HistoryService(backend_url, self.auth.access_token)
        self.last_query = ""
        self.conversation_manager = ConversationManager()
        self.state_manager = AssistantStateManager()
        self.language_var = tk.StringVar(value=self.settings.preferred_language)
        self.user_name = (
            existing_user.get("fullName")
            if existing_user
            else ("Signed-in (offline)" if self.auth.access_token else None)
        )

        self.listener = DesktopVoiceListener(
            detector=self.detector,
            client=self.client,
            on_status=lambda state, msg: self.root.after(0, self._update_status, state, msg),
            on_result=lambda data: self.root.after(0, self._display_result, data),
            on_error=lambda err: self.root.after(0, self._display_error, err),
            get_language=lambda: self.language_var.get(),
            microphone_device=self.settings.microphone_device,
            cooldown_seconds=2.0,
            input_volume=self.settings.input_volume,
            speech_volume=self.settings.speech_volume,
            speech_speed=self.settings.speech_speed,
        )
        self.listener.set_muted(self.settings.muted)

        self._build_ui(wake_word, auto_listen)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        if auto_listen:
            self.root.after(500, self._start_listening)
        else:
            self.root.after(100, lambda: self._update_status("ready", "Ready"))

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
        self.mute_btn = tk.Button(
            controls,
            text="Mute" if not self.settings.muted else "Unmute",
            command=self._toggle_mute,
            bg="#1e293b",
            fg="#cbd5e1",
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            padx=10,
            pady=6,
        )
        self.mute_btn.pack(side=tk.LEFT, padx=(8, 0))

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

        account_frame = tk.Frame(controls, bg="#090d16")
        account_frame.pack(side=tk.RIGHT, padx=(8, 0))
        self.account_label = tk.Label(
            account_frame,
            text=f"Account: {self.user_name or 'Guest'}",
            fg="#94a3b8",
            bg="#090d16",
            font=("Segoe UI", 9),
        )
        self.account_label.pack(side=tk.LEFT, padx=(0, 6))
        tk.Button(
            account_frame,
            text="Sign in",
            command=self._show_login,
            bg="#1e293b",
            fg="#e2e8f0",
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            padx=8,
            pady=4,
        ).pack(side=tk.LEFT)
        tk.Button(
            account_frame,
            text="Settings",
            command=self._show_settings,
            bg="#1e293b",
            fg="#e2e8f0",
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            padx=8,
            pady=4,
        ).pack(side=tk.LEFT, padx=(6, 0))
        tk.Button(
            account_frame,
            text="History",
            command=self._show_history,
            bg="#1e293b",
            fg="#e2e8f0",
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            padx=8,
            pady=4,
        ).pack(side=tk.LEFT, padx=(6, 0))
        tk.Button(
            account_frame,
            text="Chrome",
            command=self._open_chrome_for_last_query,
            bg="#1e293b",
            fg="#e2e8f0",
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            padx=8,
            pady=4,
        ).pack(side=tk.LEFT, padx=(6, 0))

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
        try:
            self.state_manager.set(state, message)
        except ValueError:
            pass
        color = STATUS_COLORS.get(state, "#64748b")
        self.indicator_canvas.itemconfig(self.indicator_dot, fill=color)
        self.status_label.configure(text=message)
        if state in {"stopped", "ready", "error"}:
            self.start_btn.configure(state=tk.NORMAL)
            self.stop_btn.configure(state=tk.DISABLED)
        elif state in {"paused"}:
            self.start_btn.configure(state=tk.NORMAL)
            self.stop_btn.configure(state=tk.NORMAL)
        else:
            self.start_btn.configure(state=tk.DISABLED)
            self.stop_btn.configure(state=tk.NORMAL)

    def _start_listening(self) -> None:
        try:
            if not self.settings.wake_word_enabled:
                self._update_status("stopped", "Stopped (Wake Word Disabled)")
                self._append_log("[Paused] Enable the wake word in Settings to start listening.")
                return
            if self.settings.muted:
                self._update_status("paused", "Paused (Microphone Muted)")
                self._append_log("[Paused] Unmute the microphone to enable wake-word detection.")
                return
            self._update_status("processing", "Initializing microphone & wake-word model...")
            self.root.update_idletasks()
            self.listener.start()
        except (MicrophoneAccessError, WakeWordError) as exc:
            self._update_status("stopped", "Stopped (Setup Error)")
            self._append_log(f"[Setup Error] {exc}\n")

    def _stop_listening(self) -> None:
        self.listener.stop()

    def _toggle_mute(self) -> None:
        self.settings.muted = not self.settings.muted
        self.listener.set_muted(self.settings.muted)
        self.settings.save()
        self.mute_btn.configure(text="Unmute" if self.settings.muted else "Mute")
        if self.settings.muted:
            self._update_status("paused", "Paused (Microphone Muted)")
            self._append_log("[Paused] Microphone muted.")
        else:
            if self.listener.is_running:
                self._update_status("listening", "Listening for Hey Arc")
            else:
                self._start_listening()
            self._append_log("[Ready] Microphone unmuted.")

    def _display_result(self, data: dict) -> None:
        transcript = data.get("transcript", "")
        self.last_query = transcript
        reply = data.get("reply", "")
        lang = data.get("language", "en")
        sources = data.get("sources") or []
        if transcript:
            self.conversation_manager.add_turn("user", transcript, lang)
        if reply:
            self.conversation_manager.add_turn("assistant", reply, lang, sources)
        if data.get("conversationId"):
            self.conversation_manager.set_conversation_id(data["conversationId"])

        self._append_log(f"You ({lang}): {transcript}")
        self._append_log(f"CampusAI: {reply}")
        if sources:
            src_lines = [f"  - {s.get('title')} ({s.get('url') or s.get('category')})" for s in sources[:4]]
            self._append_log("Sources:\n" + "\n".join(src_lines))
            if self.settings.online_research_enabled and any(s.get("url") for s in sources):
                self._append_log("Use the existing backend citations above; Chrome search can be opened from Settings.")
        self._append_log("-" * 48)

    def _open_chrome_for_last_query(self) -> None:
        query = self.last_query or "CampusAI college information"
        if open_chrome_search(query):
            self._append_log(f"Opened Chrome search for: {query}")
        else:
            messagebox.showerror("Chrome", "Could not open Google Chrome.")

    def _display_error(self, error_msg: str) -> None:
        self.state_manager.set("error", error_msg)
        self._update_status("error", "Error")
        self._append_log(f"[Error] {error_msg}\n")

    def _show_login(self) -> None:
        if self.auth.access_token:
            if messagebox.askyesno("Account", "Sign out of the current CampusAI account?"):
                self.auth.logout()
                self.client.set_access_token(None)
                self.history.set_access_token(None)
                self.user_name = None
                self.account_label.configure(text="Account: Guest")
                self.client.conversation_id = None
                self._append_log("Signed out. Guest questions will not be saved.")
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("CampusAI Sign In")
        dialog.geometry("360x220")
        dialog.configure(bg="#101626")
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="Sign in to CampusAI", fg="#f8fafc", bg="#101626",
                 font=("Segoe UI", 12, "bold")).pack(pady=(18, 12))
        email_var = tk.StringVar()
        password_var = tk.StringVar()
        tk.Label(dialog, text="Email", fg="#94a3b8", bg="#101626").pack(anchor="w", padx=32)
        tk.Entry(dialog, textvariable=email_var, width=36).pack(padx=32)
        tk.Label(dialog, text="Password", fg="#94a3b8", bg="#101626").pack(anchor="w", padx=32, pady=(8, 0))
        tk.Entry(dialog, textvariable=password_var, show="*", width=36).pack(padx=32)

        def submit() -> None:
            try:
                user = self.auth.login(email_var.get(), password_var.get())
                self.client.set_access_token(self.auth.access_token)
                self.history.set_access_token(self.auth.access_token)
                self.client.conversation_id = None
                self.user_name = user.get("fullName")
                self.account_label.configure(text=f"Account: {self.user_name}")
                self._append_log(f"Signed in as {self.user_name}. Voice conversations will be saved.")
                dialog.destroy()
            except AuthenticationError as exc:
                messagebox.showerror("Sign In Failed", str(exc), parent=dialog)

        tk.Button(dialog, text="Sign In", command=submit, bg="#6366f1", fg="white",
                  relief=tk.FLAT, padx=14, pady=6).pack(pady=14)

    def _show_settings(self) -> None:
        window = tk.Toplevel(self.root)
        window.title("Assistant Settings")
        window.geometry("480x520")
        window.configure(bg="#101626")
        window.transient(self.root)

        wake_enabled = tk.BooleanVar(value=self.settings.wake_word_enabled)
        threshold = tk.DoubleVar(value=self.settings.wake_word_threshold)
        auto_listen = tk.BooleanVar(value=self.settings.automatic_listening)
        online = tk.BooleanVar(value=self.settings.online_research_enabled)
        privacy = tk.BooleanVar(value=self.settings.privacy_store_transcripts)
        volume = tk.DoubleVar(value=self.settings.input_volume)
        speech_volume = tk.DoubleVar(value=self.settings.speech_volume)
        speech_speed = tk.DoubleVar(value=self.settings.speech_speed)
        language = tk.StringVar(value=self.settings.preferred_language)

        mic_names: list[str] = []
        mic_values: dict[str, object] = {}
        try:
            import sounddevice as sd
            for index, device in enumerate(sd.query_devices()):
                if device.get("max_input_channels", 0) > 0:
                    label = f"{index}: {device.get('name', 'Microphone')}"
                    mic_names.append(label)
                    mic_values[label] = str(index)
        except Exception:
            mic_names = ["Default microphone"]
            mic_values["Default microphone"] = None

        def row(label: str) -> tk.Frame:
            frame = tk.Frame(window, bg="#101626", padx=20)
            frame.pack(fill=tk.X, pady=4)
            tk.Label(frame, text=label, fg="#e2e8f0", bg="#101626",
                     width=22, anchor="w").pack(side=tk.LEFT)
            return frame

        mic_frame = row("Microphone")
        mic_var = tk.StringVar(value=mic_names[0] if mic_names else "Default microphone")
        mic_combo = ttk.Combobox(mic_frame, textvariable=mic_var, values=mic_names, state="readonly")
        mic_combo.pack(side=tk.LEFT, fill=tk.X, expand=True)

        threshold_frame = row("Wake threshold")
        tk.Scale(threshold_frame, from_=0.1, to=0.95, resolution=0.05, orient=tk.HORIZONTAL,
                 variable=threshold, bg="#101626", fg="#e2e8f0", highlightthickness=0).pack(fill=tk.X, expand=True)

        volume_frame = row("Input volume")
        tk.Scale(volume_frame, from_=0.0, to=2.0, resolution=0.05, orient=tk.HORIZONTAL,
                 variable=volume, bg="#101626", fg="#e2e8f0", highlightthickness=0).pack(fill=tk.X, expand=True)

        speech_volume_frame = row("Speech volume")
        tk.Scale(speech_volume_frame, from_=0.0, to=1.0, resolution=0.05, orient=tk.HORIZONTAL,
                 variable=speech_volume, bg="#101626", fg="#e2e8f0", highlightthickness=0).pack(fill=tk.X, expand=True)

        speech_speed_frame = row("Speech speed")
        tk.Scale(speech_speed_frame, from_=0.5, to=2.0, resolution=0.05, orient=tk.HORIZONTAL,
                 variable=speech_speed, bg="#101626", fg="#e2e8f0", highlightthickness=0).pack(fill=tk.X, expand=True)

        for label, var in [
            ("Wake word enabled", wake_enabled),
            ("Automatic listening", auto_listen),
            ("Automatic online research", online),
            ("Store transcripts for signed-in account", privacy),
        ]:
            frame = row(label)
            tk.Checkbutton(frame, variable=var, bg="#101626", fg="#e2e8f0",
                           selectcolor="#1e293b", activebackground="#101626").pack(side=tk.LEFT)

        lang_frame = row("Preferred language")
        ttk.Combobox(lang_frame, textvariable=language, values=["auto", "en", "hi", "kn"],
                     state="readonly", width=10).pack(side=tk.LEFT)

        privacy_frame = row("Privacy")
        tk.Label(
            privacy_frame,
            text="Raw audio is never stored",
            fg="#94a3b8",
            bg="#101626",
            anchor="w",
        ).pack(side=tk.LEFT)

        startup_frame = row("Application startup")
        tk.Label(
            startup_frame,
            text="Automatic listening and manual launch",
            fg="#94a3b8",
            bg="#101626",
            anchor="w",
        ).pack(side=tk.LEFT)

        def save() -> None:
            mic_value = mic_values.get(mic_var.get())
            self.settings.wake_word_enabled = bool(wake_enabled.get())
            self.settings.wake_word_threshold = float(threshold.get())
            self.settings.automatic_listening = bool(auto_listen.get())
            self.settings.online_research_enabled = bool(online.get())
            self.settings.privacy_store_transcripts = bool(privacy.get())
            self.settings.input_volume = float(volume.get())
            self.settings.speech_volume = float(speech_volume.get())
            self.settings.speech_speed = float(speech_speed.get())
            self.settings.microphone_device = mic_value if isinstance(mic_value, str) else None
            self.settings.preferred_language = language.get()
            self.settings.save()
            self.detector.threshold = self.settings.wake_word_threshold
            self.language_var.set(self.settings.preferred_language)
            self.listener.microphone_device = self.settings.microphone_device
            self.listener.set_microphone_device(self.settings.microphone_device)
            self.listener.set_input_volume(self.settings.input_volume)
            self.listener.set_speech_settings(
                self.settings.speech_volume,
                self.settings.speech_speed,
            )
            window.destroy()
            self._append_log("Settings saved.")

        tk.Button(window, text="Save Settings", command=save, bg="#6366f1", fg="white",
                  relief=tk.FLAT, padx=14, pady=8).pack(pady=16)

    def _show_history(self) -> None:
        if not self.auth.access_token:
            messagebox.showinfo("Chat History", "Sign in to view saved CampusAI conversations.")
            return
        try:
            conversations = self.history.list_conversations()
        except Exception as exc:
            messagebox.showerror("History Unavailable", str(exc))
            return
        if not conversations:
            messagebox.showinfo("Chat History", "No saved conversations yet.")
            return

        window = tk.Toplevel(self.root)
        window.title("Saved Conversations")
        window.geometry("620x430")
        window.configure(bg="#101626")
        text = scrolledtext.ScrolledText(window, wrap=tk.WORD, bg="#090d16", fg="#e2e8f0",
                                         font=("Segoe UI", 10), padx=12, pady=10)
        text.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
        for conv in conversations[:20]:
            try:
                detail = self.history.get_conversation(conv["id"])
            except Exception as exc:
                text.insert(tk.END, f"[Could not load {conv.get('title')}: {exc}]\n\n")
                continue
            text.insert(tk.END, f"{conv.get('title', 'Conversation')}\n")
            for message in detail.get("messages", []):
                role = "You" if message["role"] == "user" else "CampusAI"
                source = f" [{message.get('source')}]" if message.get("source") else ""
                text.insert(tk.END, f"{role}{source}: {message['content']}\n")
            text.insert(tk.END, "-" * 48 + "\n")
        text.configure(state=tk.DISABLED)

    def _on_close(self) -> None:
        self.listener.stop()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    DesktopAssistantApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
