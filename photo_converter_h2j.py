import os
import subprocess
import sys
import threading
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image
from pillow_heif import register_heif_opener

register_heif_opener()

SUPPORTED_EXTS = (".heic", ".heif")

# Set to False at any time to restore the native Windows title bar
FRAMELESS_MODE = True

# Color palette (light, dark) — compatible with CustomTkinter appearance modes
BG_APP = ("#F2F2F7", "#111113")
BG_CARD = ("#FFFFFF", "#1C1C1F")
BORDER_CARD = ("#E2E2E7", "#2C2C30")
BORDER_WINDOW = ("#CFCFD6", "#3A3A40")
BG_INPUT = ("#F5F5F7", "#26262A")
TEXT_PRIMARY = ("#1D1D1F", "#F5F5F7")
TEXT_MUTED = ("#6E6E73", "#98989F")
ACCENT = ("#0071E3", "#0A84FF")
ACCENT_HOVER = ("#005EC2", "#2693FF")
BTN_SECONDARY = ("#E8E8ED", "#2C2C30")
BTN_SECONDARY_HOVER = ("#DCDCE3", "#3A3A3F")
DANGER = ("#D92D20", "#F04438")
DANGER_HOVER = ("#B42318", "#D92D20")
WIN_BTN_HOVER = ("#E2E2E7", "#2C2C30")

PILL_OK_BG = ("#ECFDF3", "#102A1C")
PILL_OK_FG = ("#067647", "#4ADE80")
PILL_SKIP_BG = ("#FFFAEB", "#2E2410")
PILL_SKIP_FG = ("#B54708", "#FBBF24")
PILL_ERR_BG = ("#FEF3F2", "#2F1517")
PILL_ERR_FG = ("#B42318", "#F87171")
PILL_INFO_BG = ("#EAF3FF", "#102338")
PILL_INFO_FG = ("#0062C4", "#60A5FA")


class PhotoConverterH2J(ctk.CTk):
    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("dark")
        self.title("Photo Converter H2J")
        self.win_width = 620
        self.win_height = 720 if FRAMELESS_MODE else 695
        self.configure(fg_color=BG_APP)

        self.cancel_event = threading.Event()
        self.is_converting = False
        self.last_output_dir = ""
        self._drag_offset_x = 0
        self._drag_offset_y = 0
        self._is_minimized = False
        self._is_dark = True
        self._has_dwm_rounding = False
        self.shell = None

        self.font_family = "Segoe UI" if sys.platform == "win32" else "Helvetica"

        if FRAMELESS_MODE:
            self.overrideredirect(True)
            self.bind("<Map>", self._on_map)
        else:
            self.minsize(560, 680)

        self._center_window()
        self._build_ui()

        if FRAMELESS_MODE:
            self.after(10, self._setup_frameless_taskbar)
        else:
            self.after(10, lambda: self._sync_native_titlebar(dark=True))

    def _center_window(self):
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = max(0, (sw - self.win_width) // 2)
        y = max(0, (sh - self.win_height) // 2)
        self.geometry(f"{self.win_width}x{self.win_height}+{x}+{y}")

    def _apply_windows_taskbar_style(self):
        if sys.platform != "win32":
            return False
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id()) or self.winfo_id()
            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            WS_EX_TOOLWINDOW = 0x00000080
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
            return True
        except Exception:
            return False

    def _setup_frameless_taskbar(self):
        self._apply_windows_taskbar_style()
        self.wm_withdraw()
        self.after(10, self._finish_frameless_show)

    def _finish_frameless_show(self):
        self.wm_deiconify()
        self._apply_windows_rounded_corners()

    def _apply_windows_rounded_corners(self):
        """Enable native Windows 11 rounded corners + matching rounded 1px border."""
        if sys.platform != "win32" or not FRAMELESS_MODE:
            return
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id()) or self.winfo_id()
            DWMWA_WINDOW_CORNER_PREFERENCE = 33
            DWMWCP_ROUND = 2
            DWMWA_BORDER_COLOR = 34

            pref = ctypes.c_int(DWMWCP_ROUND)
            hr = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, ctypes.byref(pref), ctypes.sizeof(pref)
            )
            if hr == 0:
                self._has_dwm_rounding = True
                # COLORREF is 0x00BBGGRR
                border_hex = BORDER_WINDOW[1] if self._is_dark else BORDER_WINDOW[0]
                r = int(border_hex[1:3], 16)
                g = int(border_hex[3:5], 16)
                b = int(border_hex[5:7], 16)
                colorref = ctypes.c_uint32((b << 16) | (g << 8) | r)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, DWMWA_BORDER_COLOR, ctypes.byref(colorref), ctypes.sizeof(colorref)
                )
                if self.shell is not None:
                    self.shell.configure(border_width=0)
        except Exception:
            pass

    def _sync_native_titlebar(self, dark):
        if sys.platform != "win32" or FRAMELESS_MODE:
            return
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id()) or self.winfo_id()
            value = ctypes.c_int(1 if dark else 0)
            for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (Win11 / Win10)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)
                )
        except Exception:
            pass

    def _start_drag(self, event):
        self._drag_offset_x = event.x_root - self.winfo_x()
        self._drag_offset_y = event.y_root - self.winfo_y()

    def _on_drag(self, event):
        x = event.x_root - self._drag_offset_x
        y = event.y_root - self._drag_offset_y
        self.geometry(f"+{x}+{y}")

    def _bind_drag(self, widget):
        widget.bind("<ButtonPress-1>", self._start_drag)
        widget.bind("<B1-Motion>", self._on_drag)

    def _minimize_window(self):
        if not FRAMELESS_MODE:
            self.iconify()
            return
        self._is_minimized = True
        self.overrideredirect(False)
        self.iconify()

    def _on_map(self, _event=None):
        if FRAMELESS_MODE and self._is_minimized and self.state() == "normal":
            self._is_minimized = False
            self.overrideredirect(True)
            self._apply_windows_taskbar_style()
            self._apply_windows_rounded_corners()

    def _font(self, size, weight="normal"):
        return ctk.CTkFont(family=self.font_family, size=size, weight=weight)

    def _build_ui(self):
        self.shell = ctk.CTkFrame(
            self,
            fg_color=BG_APP,
            corner_radius=0,
            border_width=1 if FRAMELESS_MODE else 0,
            border_color=BORDER_WINDOW,
        )
        self.shell.pack(fill="both", expand=True)
        shell = self.shell

        if FRAMELESS_MODE:
            drag_bar = ctk.CTkFrame(shell, fg_color="transparent", height=32, corner_radius=0)
            drag_bar.pack(fill="x", padx=2, pady=(2, 0))
            drag_bar.pack_propagate(False)

            drag_title = ctk.CTkLabel(
                drag_bar,
                text="Photo Converter H2J",
                font=self._font(11),
                text_color=TEXT_MUTED,
            )
            drag_title.pack(side="left", padx=(14, 0))

            btn_close = ctk.CTkButton(
                drag_bar,
                text="×",
                width=38,
                height=28,
                corner_radius=6,
                fg_color="transparent",
                hover_color=DANGER,
                text_color=TEXT_MUTED,
                font=self._font(16),
                command=self.destroy,
            )
            btn_close.pack(side="right", padx=(2, 4))
            btn_close.bind("<Enter>", lambda _e: btn_close.configure(text_color="#FFFFFF"))
            btn_close.bind("<Leave>", lambda _e: btn_close.configure(text_color=TEXT_MUTED))

            btn_min = ctk.CTkButton(
                drag_bar,
                text="─",
                width=38,
                height=28,
                corner_radius=6,
                fg_color="transparent",
                hover_color=WIN_BTN_HOVER,
                text_color=TEXT_MUTED,
                font=self._font(12, "bold"),
                command=self._minimize_window,
            )
            btn_min.pack(side="right")

            self._bind_drag(drag_bar)
            self._bind_drag(drag_title)

        container = ctk.CTkFrame(shell, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=22, pady=(6 if FRAMELESS_MODE else 16, 14))

        # --- Header ---
        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", pady=(0, 12))
        if FRAMELESS_MODE:
            self._bind_drag(header)

        title_group = ctk.CTkFrame(header, fg_color="transparent")
        title_group.pack(side="left", fill="x", expand=True)

        badge = ctk.CTkLabel(
            title_group,
            text="H2J",
            width=44,
            height=44,
            corner_radius=12,
            fg_color=ACCENT,
            text_color="#FFFFFF",
            font=self._font(14, "bold"),
        )
        badge.pack(side="left", padx=(0, 12))

        title_text = ctk.CTkFrame(title_group, fg_color="transparent")
        title_text.pack(side="left")

        ctk.CTkLabel(
            title_text,
            text="Photo Converter H2J",
            font=self._font(21, "bold"),
            text_color=TEXT_PRIMARY,
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_text,
            text="Convert HEIC and HEIF files to JPEG while preserving quality",
            font=self._font(12),
            text_color=TEXT_MUTED,
            anchor="w",
        ).pack(anchor="w")

        self.theme_switch = ctk.CTkSegmentedButton(
            header,
            values=["Light", "Dark"],
            command=self._on_theme_change,
            font=self._font(12, "bold"),
            height=32,
            corner_radius=8,
            selected_color=ACCENT,
            selected_hover_color=ACCENT_HOVER,
            unselected_color=BTN_SECONDARY,
            unselected_hover_color=BTN_SECONDARY_HOVER,
            text_color=TEXT_PRIMARY,
        )
        self.theme_switch.set("Dark")
        self.theme_switch.pack(side="right", anchor="center")

        # --- Card 1: Folders ---
        card_folders_outer, card_folders = self._create_card(container)
        card_folders_outer.pack(fill="x", pady=(0, 10))

        input_header = ctk.CTkFrame(card_folders, fg_color="transparent")
        input_header.pack(fill="x")
        ctk.CTkLabel(
            input_header,
            text="Source folder (HEIC / HEIF)",
            font=self._font(13, "bold"),
            text_color=TEXT_PRIMARY,
        ).pack(side="left")

        self.badge_found = ctk.CTkLabel(
            input_header,
            text="No folder selected",
            font=self._font(11, "bold"),
            fg_color=PILL_INFO_BG,
            text_color=PILL_INFO_FG,
            corner_radius=999,
            padx=10,
            height=22,
        )
        self.badge_found.pack(side="right")

        row_in = ctk.CTkFrame(card_folders, fg_color="transparent")
        row_in.pack(fill="x", pady=(6, 10))

        self.entry_input = ctk.CTkEntry(
            row_in,
            placeholder_text="Select the folder containing your HEIC / HEIF photos...",
            height=38,
            corner_radius=10,
            border_width=1,
            border_color=BORDER_CARD,
            fg_color=BG_INPUT,
            text_color=TEXT_PRIMARY,
            font=self._font(12),
        )
        self.entry_input.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry_input.bind("<FocusOut>", lambda _e: self._refresh_file_count())

        self.btn_input = ctk.CTkButton(
            row_in,
            text="Browse…",
            width=96,
            height=38,
            corner_radius=10,
            fg_color=BTN_SECONDARY,
            hover_color=BTN_SECONDARY_HOVER,
            text_color=TEXT_PRIMARY,
            font=self._font(12, "bold"),
            command=lambda: self._select_folder(output=False),
        )
        self.btn_input.pack(side="right")

        ctk.CTkLabel(
            card_folders,
            text="Destination folder (JPEG)",
            font=self._font(13, "bold"),
            text_color=TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x")

        row_out = ctk.CTkFrame(card_folders, fg_color="transparent")
        row_out.pack(fill="x", pady=(6, 0))

        self.entry_output = ctk.CTkEntry(
            row_out,
            placeholder_text="Where to save converted JPEG files...",
            height=38,
            corner_radius=10,
            border_width=1,
            border_color=BORDER_CARD,
            fg_color=BG_INPUT,
            text_color=TEXT_PRIMARY,
            font=self._font(12),
        )
        self.entry_output.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.btn_output = ctk.CTkButton(
            row_out,
            text="Browse…",
            width=96,
            height=38,
            corner_radius=10,
            fg_color=BTN_SECONDARY,
            hover_color=BTN_SECONDARY_HOVER,
            text_color=TEXT_PRIMARY,
            font=self._font(12, "bold"),
            command=lambda: self._select_folder(output=True),
        )
        self.btn_output.pack(side="right")

        # --- Card 2: Options ---
        card_opts_outer, card_opts = self._create_card(container)
        card_opts_outer.pack(fill="x", pady=(0, 10))

        q_header = ctk.CTkFrame(card_opts, fg_color="transparent")
        q_header.pack(fill="x")

        ctk.CTkLabel(
            q_header,
            text="JPEG quality",
            font=self._font(13, "bold"),
            text_color=TEXT_PRIMARY,
        ).pack(side="left")

        self.lbl_quality = ctk.CTkLabel(
            q_header,
            text="90%",
            font=self._font(12, "bold"),
            fg_color=PILL_INFO_BG,
            text_color=PILL_INFO_FG,
            corner_radius=999,
            width=50,
            height=22,
        )
        self.lbl_quality.pack(side="right")

        self.slider_quality = ctk.CTkSlider(
            card_opts,
            from_=60,
            to=100,
            number_of_steps=40,
            height=18,
            button_color=ACCENT,
            button_hover_color=ACCENT_HOVER,
            progress_color=ACCENT,
            fg_color=BTN_SECONDARY,
            command=self._on_quality_change,
        )
        self.slider_quality.set(90)
        self.slider_quality.pack(fill="x", pady=(6, 10))

        toggles = ctk.CTkFrame(card_opts, fg_color="transparent")
        toggles.pack(fill="x")
        toggles.grid_columnconfigure((0, 1), weight=1)

        self.var_subfolders = ctk.BooleanVar(value=False)
        self.var_overwrite = ctk.BooleanVar(value=False)
        self.var_exif = ctk.BooleanVar(value=True)

        self.switch_subfolders = ctk.CTkSwitch(
            toggles,
            text="Include subfolders",
            variable=self.var_subfolders,
            command=self._refresh_file_count,
            font=self._font(12),
            text_color=TEXT_PRIMARY,
            progress_color=ACCENT,
        )
        self.switch_subfolders.grid(row=0, column=0, sticky="w", pady=(0, 6))

        self.switch_overwrite = ctk.CTkSwitch(
            toggles,
            text="Overwrite existing files",
            variable=self.var_overwrite,
            font=self._font(12),
            text_color=TEXT_PRIMARY,
            progress_color=ACCENT,
        )
        self.switch_overwrite.grid(row=0, column=1, sticky="w", pady=(0, 6))

        self.switch_exif = ctk.CTkSwitch(
            toggles,
            text="Keep EXIF metadata and color profile",
            variable=self.var_exif,
            font=self._font(12),
            text_color=TEXT_PRIMARY,
            progress_color=ACCENT,
        )
        self.switch_exif.grid(row=1, column=0, columnspan=2, sticky="w")

        # --- Card 3: Progress ---
        card_progress_outer, card_progress = self._create_card(container)
        card_progress_outer.pack(fill="x", pady=(0, 12))

        status_row = ctk.CTkFrame(card_progress, fg_color="transparent")
        status_row.pack(fill="x")

        self.lbl_status = ctk.CTkLabel(
            status_row,
            text="Ready to convert",
            font=self._font(13, "bold"),
            text_color=TEXT_PRIMARY,
            anchor="w",
        )
        self.lbl_status.pack(side="left", fill="x", expand=True)

        self.lbl_percent = ctk.CTkLabel(
            status_row,
            text="0%",
            font=self._font(13, "bold"),
            text_color=ACCENT,
        )
        self.lbl_percent.pack(side="right")

        self.progress_bar = ctk.CTkProgressBar(
            card_progress,
            height=10,
            corner_radius=5,
            fg_color=BTN_SECONDARY,
            progress_color=ACCENT,
        )
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", pady=(8, 8))

        self.lbl_current = ctk.CTkLabel(
            card_progress,
            text="Select both folders and click “Convert now”.",
            font=self._font(11),
            text_color=TEXT_MUTED,
            anchor="w",
        )
        self.lbl_current.pack(fill="x", pady=(0, 8))

        stats_row = ctk.CTkFrame(card_progress, fg_color="transparent")
        stats_row.pack(fill="x")
        stats_row.grid_columnconfigure((0, 1, 2), weight=1)

        self.pill_ok = self._create_stat_pill(stats_row, "Converted: 0", PILL_OK_BG, PILL_OK_FG, 0)
        self.pill_skip = self._create_stat_pill(stats_row, "Skipped: 0", PILL_SKIP_BG, PILL_SKIP_FG, 1)
        self.pill_err = self._create_stat_pill(stats_row, "Errors: 0", PILL_ERR_BG, PILL_ERR_FG, 2)

        # --- Actions ---
        actions = ctk.CTkFrame(container, fg_color="transparent")
        actions.pack(fill="x", pady=(0, 6))

        self.btn_convert = ctk.CTkButton(
            actions,
            text="Convert now",
            height=44,
            corner_radius=12,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            text_color="#FFFFFF",
            font=self._font(14, "bold"),
            command=self.start_conversion,
        )
        self.btn_convert.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.btn_cancel = ctk.CTkButton(
            actions,
            text="Cancel",
            width=96,
            height=44,
            corner_radius=12,
            fg_color=DANGER,
            hover_color=DANGER_HOVER,
            text_color="#FFFFFF",
            font=self._font(13, "bold"),
            state="disabled",
            command=self._cancel_conversion,
        )
        self.btn_cancel.pack(side="left", padx=(0, 8))

        self.btn_open = ctk.CTkButton(
            actions,
            text="Open folder",
            width=116,
            height=44,
            corner_radius=12,
            fg_color=BTN_SECONDARY,
            hover_color=BTN_SECONDARY_HOVER,
            text_color=TEXT_PRIMARY,
            font=self._font(13, "bold"),
            state="disabled",
            command=self._open_output_folder,
        )
        self.btn_open.pack(side="right")

        # --- Footer ---
        ctk.CTkLabel(
            container,
            text="by Zanna1970 · v.03.2026",
            font=self._font(11),
            text_color=TEXT_MUTED,
        ).pack(pady=(4, 0))

    def _create_card(self, parent):
        outer = ctk.CTkFrame(
            parent,
            fg_color=BG_CARD,
            corner_radius=14,
            border_width=1,
            border_color=BORDER_CARD,
        )
        inner = ctk.CTkFrame(outer, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=16, pady=12)
        return outer, inner

    def _create_stat_pill(self, parent, text, bg, fg, col):
        padx = (0, 6) if col == 0 else ((6, 0) if col == 2 else (3, 3))
        lbl = ctk.CTkLabel(
            parent,
            text=text,
            height=30,
            corner_radius=8,
            fg_color=bg,
            text_color=fg,
            font=self._font(12, "bold"),
        )
        lbl.grid(row=0, column=col, sticky="ew", padx=padx)
        return lbl

    def _on_theme_change(self, value):
        is_dark = value == "Dark"
        self._is_dark = is_dark
        ctk.set_appearance_mode("dark" if is_dark else "light")
        if FRAMELESS_MODE:
            self._apply_windows_rounded_corners()
        else:
            self._sync_native_titlebar(dark=is_dark)

    def _on_quality_change(self, value):
        self.lbl_quality.configure(text=f"{int(round(value))}%")

    def _select_folder(self, output=False):
        folder = filedialog.askdirectory()
        if not folder:
            return
        folder = os.path.normpath(folder)
        if output:
            self.entry_output.delete(0, "end")
            self.entry_output.insert(0, folder)
            if os.path.isdir(folder):
                self.last_output_dir = folder
                self.btn_open.configure(state="normal")
        else:
            self.entry_input.delete(0, "end")
            self.entry_input.insert(0, folder)
            if not self.entry_output.get().strip():
                suggested = os.path.join(folder, "JPEG_Export")
                self.entry_output.insert(0, suggested)
            self._refresh_file_count()

    def _scan_files(self, input_dir, output_dir, include_subfolders):
        results = []
        if not os.path.isdir(input_dir):
            return results

        out_abs = os.path.abspath(output_dir) if output_dir else ""

        if include_subfolders:
            for root, dirs, files in os.walk(input_dir):
                # Avoid scanning the output folder if it lives inside the input folder
                if out_abs:
                    dirs[:] = [
                        d for d in dirs
                        if os.path.abspath(os.path.join(root, d)) != out_abs
                    ]
                for fname in sorted(files):
                    if fname.lower().endswith(SUPPORTED_EXTS):
                        full_path = os.path.join(root, fname)
                        rel_dir = os.path.relpath(root, input_dir)
                        results.append((full_path, rel_dir, fname))
        else:
            for fname in sorted(os.listdir(input_dir)):
                full_path = os.path.join(input_dir, fname)
                if os.path.isfile(full_path) and fname.lower().endswith(SUPPORTED_EXTS):
                    results.append((full_path, ".", fname))

        return results

    def _refresh_file_count(self):
        input_dir = self.entry_input.get().strip()
        output_dir = self.entry_output.get().strip()
        if not os.path.isdir(input_dir):
            self.badge_found.configure(text="No folder selected")
            return
        files = self._scan_files(input_dir, output_dir, self.var_subfolders.get())
        count = len(files)
        label = "1 file found" if count == 1 else f"{count} files found"
        self.badge_found.configure(text=label)

    def _set_controls_enabled(self, enabled):
        state = "normal" if enabled else "disabled"
        self.btn_convert.configure(state=state)
        self.btn_input.configure(state=state)
        self.btn_output.configure(state=state)
        self.entry_input.configure(state=state)
        self.entry_output.configure(state=state)
        self.slider_quality.configure(state=state)
        self.switch_subfolders.configure(state=state)
        self.switch_overwrite.configure(state=state)
        self.switch_exif.configure(state=state)
        self.btn_cancel.configure(state="disabled" if enabled else "normal")

    def _update_ui_progress(self, fraction, percent_text, status_text, current_text, ok, skipped, errors):
        self.progress_bar.set(fraction)
        self.lbl_percent.configure(text=percent_text)
        self.lbl_status.configure(text=status_text)
        self.lbl_current.configure(text=current_text)
        self.pill_ok.configure(text=f"Converted: {ok}")
        self.pill_skip.configure(text=f"Skipped: {skipped}")
        self.pill_err.configure(text=f"Errors: {errors}")

    def _cancel_conversion(self):
        if self.is_converting:
            self.cancel_event.set()
            self.btn_cancel.configure(state="disabled")
            self.lbl_status.configure(text="Cancelling…")

    def _open_output_folder(self):
        target = self.last_output_dir or self.entry_output.get().strip()
        if not target or not os.path.isdir(target):
            messagebox.showinfo("Info", "The destination folder does not exist yet.")
            return
        if sys.platform == "win32":
            os.startfile(target)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", target])
        else:
            subprocess.Popen(["xdg-open", target])

    def start_conversion(self):
        input_dir = self.entry_input.get().strip()
        output_dir = self.entry_output.get().strip()

        if not input_dir or not output_dir:
            messagebox.showwarning("Warning", "Please select both folders.")
            return

        if not os.path.isdir(input_dir):
            messagebox.showerror("Error", "The source folder does not exist.")
            return

        os.makedirs(output_dir, exist_ok=True)
        self.last_output_dir = output_dir

        files = self._scan_files(input_dir, output_dir, self.var_subfolders.get())
        if not files:
            messagebox.showinfo("Info", "No .HEIC or .HEIF files found.")
            return

        quality = int(round(self.slider_quality.get()))
        overwrite = self.var_overwrite.get()
        keep_exif = self.var_exif.get()

        self.cancel_event.clear()
        self.is_converting = True
        self._set_controls_enabled(False)
        self.btn_open.configure(state="normal")
        self._update_ui_progress(0.0, "0%", "Converting…", "Preparing…", 0, 0, 0)

        threading.Thread(
            target=self._run_conversion,
            args=(output_dir, files, quality, overwrite, keep_exif),
            daemon=True,
        ).start()

    def _run_conversion(self, output_dir, files, quality, overwrite, keep_exif):
        total = len(files)
        ok = 0
        skipped = 0
        errors = 0
        cancelled = False

        try:
            for i, (src_path, rel_dir, fname) in enumerate(files):
                if self.cancel_event.is_set():
                    cancelled = True
                    break

                base_name = os.path.splitext(fname)[0]
                dest_dir = output_dir if rel_dir == "." else os.path.join(output_dir, rel_dir)
                dest_path = os.path.join(dest_dir, f"{base_name}.jpg")

                if os.path.exists(dest_path) and not overwrite:
                    skipped += 1
                    current_text = f"Skipped (already exists): {base_name}"
                else:
                    try:
                        os.makedirs(dest_dir, exist_ok=True)
                        with Image.open(src_path) as img:
                            save_kwargs = {"quality": quality}
                            if keep_exif:
                                exif = img.info.get("exif")
                                if exif:
                                    save_kwargs["exif"] = exif
                                icc_profile = img.info.get("icc_profile")
                                if icc_profile:
                                    save_kwargs["icc_profile"] = icc_profile

                            if img.mode not in ("RGB", "L"):
                                img = img.convert("RGB")

                            img.save(dest_path, "JPEG", **save_kwargs)
                        ok += 1
                        current_text = f"Converted: {base_name}.jpg"
                    except Exception as exc:
                        errors += 1
                        current_text = f"Error on {fname}: {exc}"
                        print(f"Error on {src_path}: {exc}")

                fraction = (i + 1) / total
                self.after(
                    0,
                    self._update_ui_progress,
                    fraction,
                    f"{int(fraction * 100)}%",
                    "Converting…",
                    current_text,
                    ok,
                    skipped,
                    errors,
                )

            if cancelled:
                done = ok + skipped + errors
                self.after(
                    0,
                    self._update_ui_progress,
                    done / total,
                    f"{int((done / total) * 100)}%",
                    "Conversion cancelled",
                    f"Processed {done} of {total} files.",
                    ok,
                    skipped,
                    errors,
                )
            else:
                self.after(
                    0,
                    self._update_ui_progress,
                    1.0,
                    "100%",
                    "Conversion complete!",
                    f"All {total} files have been processed.",
                    ok,
                    skipped,
                    errors,
                )
        finally:
            self.is_converting = False
            self.after(0, self._set_controls_enabled, True)


if __name__ == "__main__":
    app = PhotoConverterH2J()
    app.mainloop()
