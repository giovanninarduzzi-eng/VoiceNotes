#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import subprocess
import urllib.parse
import webbrowser
import platform
import os
from datetime import datetime
from pathlib import Path

RECORDINGS_DIR = Path.home() / "VoiceNotes" / "recordings"
RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)

IS_WINDOWS = platform.system() == "Windows"


class VoiceNotesApp:
    def __init__(self, root):
        self.root = root
        self.root.title("VoiceNotes")
        self.root.geometry("960x620")
        self.root.configure(bg="#1e1e2e")

        self.model = None
        self.current_model_name = None
        self.recording_process = None
        self.is_recording = False
        self.current_audio = None
        self.current_item = None
        self.all_recordings = []
        self.filtered_recordings = []

        self._build_ui()
        self._load_recordings()

    # ── UI ──────────────────────────────────────────────────────────────

    def _build_ui(self):
        # Top bar
        top = tk.Frame(self.root, bg="#181825", pady=10)
        top.pack(fill=tk.X)

        self.btn_record = tk.Button(
            top, text="⏺  Registra", command=self._toggle_record,
            bg="#f38ba8", fg="white", font=("Arial", 13, "bold"),
            relief=tk.FLAT, padx=18, pady=7, cursor="hand2"
        )
        self.btn_record.pack(side=tk.LEFT, padx=16)

        tk.Label(top, text="Modello:", bg="#181825", fg="#cdd6f4",
                 font=("Arial", 11)).pack(side=tk.LEFT, padx=(16, 4))

        self.model_var = tk.StringVar(value="base")
        ttk.Combobox(
            top, textvariable=self.model_var,
            values=["tiny", "base", "small", "medium"],
            width=9, state="readonly"
        ).pack(side=tk.LEFT)

        self.status_var = tk.StringVar(value="Pronto")
        tk.Label(top, textvariable=self.status_var, bg="#181825",
                 fg="#a6adc8", font=("Arial", 11)).pack(side=tk.LEFT, padx=16)

        # Main paned area
        paned = tk.PanedWindow(self.root, orient=tk.HORIZONTAL,
                               bg="#1e1e2e", sashwidth=6)
        paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # ── Left panel ──────────────────────────────
        left = tk.Frame(paned, bg="#1e1e2e")
        paned.add(left, width=310)

        tk.Label(left, text="Registrazioni", bg="#1e1e2e", fg="#cdd6f4",
                 font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=(0, 6))

        # Search
        self.search_var = tk.StringVar()
        self.search_var.trace("w", self._filter_list)
        search = tk.Entry(left, textvariable=self.search_var,
                          bg="#313244", fg="#cdd6f4", insertbackground="#cdd6f4",
                          relief=tk.FLAT, font=("Arial", 11))
        search.pack(fill=tk.X, pady=(0, 6), ipady=5)
        tk.Label(left, text="🔍 Cerca...", bg="#1e1e2e", fg="#585b70",
                 font=("Arial", 9)).place(in_=search, x=6, y=5)

        # Listbox
        lf = tk.Frame(left, bg="#1e1e2e")
        lf.pack(fill=tk.BOTH, expand=True)

        sb = tk.Scrollbar(lf, bg="#313244")
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        self.listbox = tk.Listbox(
            lf, yscrollcommand=sb.set, font=("Arial", 10),
            bg="#181825", fg="#cdd6f4", selectbackground="#89b4fa",
            selectforeground="#1e1e2e", relief=tk.FLAT, borderwidth=0,
            activestyle="none"
        )
        self.listbox.pack(fill=tk.BOTH, expand=True)
        sb.config(command=self.listbox.yview)
        self.listbox.bind("<<ListboxSelect>>", self._on_select)

        # ── Right panel ─────────────────────────────
        right = tk.Frame(paned, bg="#1e1e2e")
        paned.add(right)

        self.detail_title = tk.Label(
            right, text="", bg="#1e1e2e", fg="#89b4fa",
            font=("Arial", 13, "bold")
        )
        self.detail_title.pack(anchor=tk.W, pady=(0, 6))

        self.text_area = scrolledtext.ScrolledText(
            right, wrap=tk.WORD, font=("Arial", 12),
            bg="#181825", fg="#cdd6f4", insertbackground="#cdd6f4",
            relief=tk.FLAT, padx=10, pady=10
        )
        self.text_area.pack(fill=tk.BOTH, expand=True)

        # Action buttons
        actions = tk.Frame(right, bg="#1e1e2e")
        actions.pack(fill=tk.X, pady=(10, 0))

        btn_style = dict(relief=tk.FLAT, padx=12, pady=6,
                         font=("Arial", 11), cursor="hand2")

        tk.Button(actions, text="▶ Riascolta", command=self._play_audio,
                  bg="#313244", fg="#cdd6f4", **btn_style).pack(side=tk.LEFT, padx=4)
        tk.Button(actions, text="📋 Copia", command=self._copy_text,
                  bg="#313244", fg="#cdd6f4", **btn_style).pack(side=tk.LEFT, padx=4)
        tk.Button(actions, text="📄 PDF", command=self._save_pdf,
                  bg="#313244", fg="#cdd6f4", **btn_style).pack(side=tk.LEFT, padx=4)
        tk.Button(actions, text="📧 Email", command=self._send_email,
                  bg="#313244", fg="#cdd6f4", **btn_style).pack(side=tk.LEFT, padx=4)
        tk.Button(actions, text="🗑 Elimina", command=self._delete,
                  bg="#f38ba8", fg="white", **btn_style).pack(side=tk.RIGHT, padx=4)

    # ── Recording ───────────────────────────────────────────────────────

    def _toggle_record(self):
        if self.is_recording:
            self._stop_recording()
        else:
            self._start_recording()

    def _start_recording(self):
        self.is_recording = True
        self.btn_record.config(text="⏹  Stop", bg="#a6e3a1")
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.current_audio = RECORDINGS_DIR / f"{timestamp}.wav"
        self.status_var.set("Registrazione in corso...")
        if IS_WINDOWS:
            self.recording_process = subprocess.Popen(
                ["sox", "-t", "waveaudio", "default", "-r", "16000", "-c", "1", str(self.current_audio)]
            )
        else:
            self.recording_process = subprocess.Popen(
                ["sox", "-d", "-r", "16000", "-c", "1", str(self.current_audio)]
            )

    def _stop_recording(self):
        self.is_recording = False
        self.btn_record.config(text="⏺  Registra", bg="#f38ba8")
        self.status_var.set("Trascrivo...")
        if self.recording_process:
            self.recording_process.terminate()
            self.recording_process.wait()
        threading.Thread(target=self._transcribe, daemon=True).start()

    def _transcribe(self):
        try:
            from faster_whisper import WhisperModel
            selected = self.model_var.get()
            if self.model is None or self.current_model_name != selected:
                self.status_var.set(f"Carico modello '{selected}'...")
                self.model = WhisperModel(selected, device="cpu", compute_type="int8")
                self.current_model_name = selected
            segments, _ = self.model.transcribe(str(self.current_audio), language="it")
            text = " ".join(s.text.strip() for s in segments)
            self.current_audio.with_suffix(".txt").write_text(text, encoding="utf-8")
            self.root.after(0, lambda: self._on_transcription_done(text))
        except Exception as e:
            self.root.after(0, lambda: self.status_var.set(f"Errore: {e}"))

    def _on_transcription_done(self, text):
        self.status_var.set("Pronto")
        self._load_recordings()
        if self.listbox.size() > 0:
            self.listbox.selection_set(0)
            self._on_select(None)

    # ── List ────────────────────────────────────────────────────────────

    def _load_recordings(self):
        self.all_recordings = sorted(RECORDINGS_DIR.glob("*.wav"), reverse=True)
        self._render_list(self.all_recordings)

    def _filter_list(self, *_):
        query = self.search_var.get().lower()
        if not query:
            self._render_list(self.all_recordings)
            return
        filtered = []
        for r in self.all_recordings:
            txt = r.with_suffix(".txt")
            content = txt.read_text(encoding="utf-8").lower() if txt.exists() else ""
            if query in content or query in r.stem:
                filtered.append(r)
        self._render_list(filtered)

    def _render_list(self, recordings):
        self.filtered_recordings = recordings
        self.listbox.delete(0, tk.END)
        for r in recordings:
            try:
                dt = datetime.strptime(r.stem, "%Y-%m-%d_%H-%M-%S")
                label = dt.strftime("%d/%m/%Y  %H:%M")
            except ValueError:
                label = r.stem
            txt = r.with_suffix(".txt")
            if txt.exists():
                preview = txt.read_text(encoding="utf-8")[:40].replace("\n", " ")
                label += f"  —  {preview}…"
            self.listbox.insert(tk.END, f"  {label}")

    def _on_select(self, _):
        sel = self.listbox.curselection()
        if not sel:
            return
        recording = self.filtered_recordings[sel[0]]
        self.current_item = recording
        try:
            dt = datetime.strptime(recording.stem, "%Y-%m-%d_%H-%M-%S")
            self.detail_title.config(text=dt.strftime("%d/%m/%Y alle %H:%M:%S"))
        except ValueError:
            self.detail_title.config(text=recording.stem)
        self.text_area.delete(1.0, tk.END)
        txt = recording.with_suffix(".txt")
        if txt.exists():
            self.text_area.insert(tk.END, txt.read_text(encoding="utf-8"))

    # ── Actions ─────────────────────────────────────────────────────────

    def _play_audio(self):
        if self.current_item and self.current_item.exists():
            if IS_WINDOWS:
                os.startfile(str(self.current_item))
            else:
                subprocess.Popen(["aplay", str(self.current_item)])

    def _copy_text(self):
        if not self.current_item:
            return
        text = self.text_area.get(1.0, tk.END).strip()
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()
        self.status_var.set("Testo copiato!")
        self.root.after(2000, lambda: self.status_var.set("Pronto"))

    def _save_pdf(self):
        if not self.current_item:
            return
        try:
            from fpdf import FPDF
        except ImportError:
            messagebox.showerror("Errore", "Installa fpdf2:\npip install fpdf2")
            return
        text = self.text_area.get(1.0, tk.END).strip()
        try:
            dt = datetime.strptime(self.current_item.stem, "%Y-%m-%d_%H-%M-%S")
            title = dt.strftime("%d/%m/%Y alle %H:%M")
        except ValueError:
            title = self.current_item.stem

        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 10, title, ln=True)
        pdf.ln(4)
        pdf.set_font("Helvetica", size=12)
        # Encode for latin-1 compatibility
        safe_text = text.encode("latin-1", errors="replace").decode("latin-1")
        pdf.multi_cell(0, 8, safe_text)
        pdf_path = self.current_item.with_suffix(".pdf")
        pdf.output(str(pdf_path))
        self.status_var.set(f"PDF salvato in {pdf_path}")
        self.root.after(3000, lambda: self.status_var.set("Pronto"))

    def _send_email(self):
        if not self.current_item:
            return
        text = self.text_area.get(1.0, tk.END).strip()
        try:
            dt = datetime.strptime(self.current_item.stem, "%Y-%m-%d_%H-%M-%S")
            subject = f"Trascrizione {dt.strftime('%d/%m/%Y %H:%M')}"
        except ValueError:
            subject = "Trascrizione VoiceNotes"
        body = urllib.parse.quote(text)
        subj = urllib.parse.quote(subject)
        webbrowser.open(f"mailto:?subject={subj}&body={body}")

    def _delete(self):
        if not self.current_item:
            return
        if messagebox.askyesno("Elimina", "Eliminare questa registrazione?"):
            for ext in [".wav", ".txt", ".pdf"]:
                p = self.current_item.with_suffix(ext)
                if p.exists():
                    p.unlink()
            self.current_item = None
            self.text_area.delete(1.0, tk.END)
            self.detail_title.config(text="")
            self._load_recordings()


if __name__ == "__main__":
    root = tk.Tk()
    app = VoiceNotesApp(root)
    root.mainloop()
