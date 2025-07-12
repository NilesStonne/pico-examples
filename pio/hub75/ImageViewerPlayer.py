import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import os
import re # For parsing the .h file

class RGB565ViewerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("RGB565 Viewer and Player")
        self.root.geometry("1000x700") # Set initial window size

        self.rgb565_raw_data = [] # Stores all raw RGB565 bytes (1D list if single image, 2D list if frames)
        self.is_sequence = False  # True if multiple frames (video/GIF)
        self.current_frame_index = -1
        self.current_display_image = None # PIL Image object for the current frame/image
        self.display_image_tk = None    # ImageTk for Tkinter canvas

        self.image_width = 0   # User-defined width
        self.image_height = 0  # Calculated height

        self.playback_id = None # Stores the ID for the after() loop for animation
        self.fps = 10 # Default FPS

        self.create_widgets()
        self.reset_ui_state()

    def create_widgets(self):
        # --- Control Frame ---
        control_frame = tk.Frame(self.root, bd=2, relief=tk.RAISED, padx=10, pady=10, bg="#e0e0e0")
        control_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

        tk.Button(control_frame, text="Load .h File", command=self.load_header_file,
                  font=("Inter", 10), bg="#3b82f6", fg="white", activebackground="#2563eb", activeforeground="white", relief=tk.RAISED, bd=2).pack(side=tk.LEFT, padx=5, pady=5)
        
        tk.Label(control_frame, text="Width:", font=("Inter", 10), bg="#e0e0e0").pack(side=tk.LEFT, padx=(15, 5), pady=5)
        self.width_entry = tk.Entry(control_frame, width=8, font=("Inter", 10))
        self.width_entry.insert(0, "128") # Default width
        self.width_entry.pack(side=tk.LEFT, padx=5, pady=5)
        self.width_entry.bind("<Return>", self.on_width_change)
        self.width_entry.bind("<FocusOut>", self.on_width_change)

        tk.Button(control_frame, text="Apply Width", command=self.on_width_change,
                  font=("Inter", 10), bg="#6b7280", fg="white", activebackground="#4b5563", activeforeground="white", relief=tk.RAISED, bd=2).pack(side=tk.LEFT, padx=5, pady=5)

        # --- Playback Controls ---
        playback_frame = tk.Frame(self.root, bd=2, relief=tk.RAISED, padx=10, pady=10, bg="#e0e0e0")
        playback_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

        tk.Label(playback_frame, text="FPS:", font=("Inter", 10), bg="#e0e0e0").pack(side=tk.LEFT, padx=(0, 5), pady=5)
        self.fps_entry = tk.Entry(playback_frame, width=5, font=("Inter", 10))
        self.fps_entry.insert(0, str(self.fps))
        self.fps_entry.pack(side=tk.LEFT, padx=5, pady=5)

        self.play_button = tk.Button(playback_frame, text="Play", command=self.play_sequence, state=tk.DISABLED,
                                     font=("Inter", 10), bg="#10b981", fg="white", activebackground="#059669", activeforeground="white", relief=tk.RAISED, bd=2)
        self.play_button.pack(side=tk.LEFT, padx=5, pady=5)

        self.stop_button = tk.Button(playback_frame, text="Stop", command=self.stop_sequence, state=tk.DISABLED,
                                     font=("Inter", 10), bg="#ef4444", fg="white", activebackground="#dc2626", activeforeground="white", relief=tk.RAISED, bd=2)
        self.stop_button.pack(side=tk.LEFT, padx=5, pady=5)

        # --- Frame Navigation Controls ---
        nav_frame = tk.Frame(self.root, bd=2, relief=tk.RAISED, padx=10, pady=10, bg="#e0e0e0")
        nav_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

        self.prev_frame_button = tk.Button(nav_frame, text="<< Prev Frame", command=self.prev_frame, state=tk.DISABLED,
                                           font=("Inter", 10), bg="#4a4a4a", fg="white", activebackground="#3a3a3a", activeforeground="white", relief=tk.RAISED, bd=2)
        self.prev_frame_button.pack(side=tk.LEFT, padx=5, pady=5)

        self.frame_label = tk.Label(nav_frame, text="Frame: -/-", font=("Inter", 10, "bold"), bg="#e0e0e0")
        self.frame_label.pack(side=tk.LEFT, padx=10, pady=5)

        self.next_frame_button = tk.Button(nav_frame, text="Next Frame >>", command=self.next_frame, state=tk.DISABLED,
                                           font=("Inter", 10), bg="#4a4a4a", fg="white", activebackground="#3a3a3a", activeforeground="white", relief=tk.RAISED, bd=2)
        self.next_frame_button.pack(side=tk.LEFT, padx=5, pady=5)

        self.frame_slider = ttk.Scale(nav_frame, from_=0, to=0, orient=tk.HORIZONTAL, command=self.on_frame_slider_change, state=tk.DISABLED)
        self.frame_slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10, pady=5)

        # --- Main Display Canvas ---
        self.display_canvas = tk.Canvas(self.root, bg="black", bd=2, relief=tk.SUNKEN)
        self.display_canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.display_canvas.bind("<Configure>", self.on_canvas_configure)

        self.status_label = tk.Label(self.root, text="Status: Ready", font=("Inter", 9), fg="gray")
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=5)

    def reset_ui_state(self):
        self.stop_sequence()
        self.rgb565_raw_data = []
        self.is_sequence = False
        self.current_frame_index = -1
        self.current_display_image = None
        self.display_image_tk = None
        self.image_width = 0
        self.image_height = 0

        self.display_canvas.delete("all")
        self.frame_label.config(text="Frame: -/-")
        self.frame_slider.config(to=0, state=tk.DISABLED)
        self.frame_slider.set(0)

        self.play_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.DISABLED)
        self.prev_frame_button.config(state=tk.DISABLED)
        self.next_frame_button.config(state=tk.DISABLED)
        self.status_label.config(text="Status: Ready")

    def on_canvas_configure(self, event=None):
        self.draw_image_on_canvas()

    def on_width_change(self, event=None):
        try:
            new_width = int(self.width_entry.get())
            if new_width <= 0:
                raise ValueError("Width must be a positive integer.")
            
            if not self.rgb565_raw_data:
                messagebox.showwarning("Warning", "Please load a .h file first.")
                return

            self.image_width = new_width
            self.calculate_height_and_display()

        except ValueError as e:
            messagebox.showerror("Invalid Width", str(e))
            self.width_entry.delete(0, tk.END)
            self.width_entry.insert(0, str(self.image_width if self.image_width > 0 else 128)) # Revert or default

    def load_header_file(self):
        self.reset_ui_state() # Reset everything before loading new file
        file_path = filedialog.askopenfilename(filetypes=[("Header files", "*.h")])
        if not file_path:
            return

        try:
            with open(file_path, 'r') as f:
                content = f.read()

            # Regex to find the array definition
            # Group 1: array name
            # Group 2: optional second dimension (for 2D array)
            # Group 3: actual byte data
            match = re.search(r'static const uint8_t __attribute__\(\(aligned\(4\)\)\) (\w+)(?:\[\d+\])?\[(\d+)\] = \{([\s\S]*?)\};', content)
            
            if not match:
                # Try for 1D array (single image)
                match = re.search(r'static const uint8_t __attribute__\(\(aligned\(4\)\)\) (\w+)\[\] = \{([\s\S]*?)\};', content)
                if not match:
                    raise ValueError("Could not find a valid static uint8_t array definition in the file.")
                
                array_name = match.group(1)
                raw_hex_data = match.group(2)
                self.is_sequence = False
                self.status_label.config(text=f"Status: Loaded single image data '{array_name}'")

            else: # Matched 2D array (sequence)
                array_name = match.group(1)
                num_elements_per_frame_str = match.group(2)
                raw_hex_data = match.group(3)
                self.is_sequence = True
                self.status_label.config(text=f"Status: Loaded sequence data '{array_name}'")

            # Extract all hex bytes
            hex_values = re.findall(r'0x([0-9a-fA-F]{2})', raw_hex_data)
            byte_values = [int(h, 16) for h in hex_values]

            if not byte_values:
                raise ValueError("No byte data found in the array.")

            if self.is_sequence:
                # Calculate num_elements_per_frame from the regex match
                num_elements_per_frame = int(num_elements_per_frame_str)
                if len(byte_values) % num_elements_per_frame != 0:
                    raise ValueError(f"Total bytes ({len(byte_values)}) not divisible by elements per frame ({num_elements_per_frame}). Data might be corrupted or array definition incorrect.")
                
                # Reshape into a list of frames
                self.rgb565_raw_data = [
                    byte_values[i:i + num_elements_per_frame]
                    for i in range(0, len(byte_values), num_elements_per_frame)
                ]
                self.current_frame_index = 0
                self.frame_slider.config(to=len(self.rgb565_raw_data) - 1, state=tk.NORMAL)
                self.frame_slider.set(0)
                self.set_sequence_controls_state(True)
            else:
                self.rgb565_raw_data = byte_values # Single list of bytes
                self.current_frame_index = 0 # Still use index 0 for single image
                self.set_sequence_controls_state(False)

            self.calculate_height_and_display()

        except Exception as e:
            messagebox.showerror("Error Loading File", str(e))
            self.reset_ui_state()

    def calculate_height_and_display(self):
        if not self.rgb565_raw_data or self.image_width <= 0:
            return

        try:
            # Get the byte data for the current frame/image
            if self.is_sequence:
                current_frame_bytes = self.rgb565_raw_data[self.current_frame_index]
            else:
                current_frame_bytes = self.rgb565_raw_data
            
            # Each pixel is 2 bytes (RGB565)
            total_pixels = len(current_frame_bytes) // 2
            if total_pixels % self.image_width != 0:
                messagebox.showwarning("Dimension Mismatch", 
                                       f"Total pixels ({total_pixels}) is not perfectly divisible by the provided width ({self.image_width}). "
                                       "Image may appear stretched or cut.")
            self.image_height = total_pixels // self.image_width

            if self.image_height <= 0:
                raise ValueError("Calculated height is zero or negative. Check width or data integrity.")

            self.display_frame(self.current_frame_index)
            self.update_frame_label()
            self.play_button.config(state=tk.NORMAL if self.is_sequence else tk.DISABLED)

        except Exception as e:
            messagebox.showerror("Dimension Error", f"Could not calculate dimensions: {e}")
            self.reset_ui_state()

    def convert_rgb565_to_rgb888(self, rgb565_bytes):
        """Converts a list of RGB565 bytes (Little Endian) to a list of RGB888 tuples."""
        rgb888_pixels = []
        for i in range(0, len(rgb565_bytes), 2):
            if i + 1 >= len(rgb565_bytes): # Ensure we have pairs of bytes
                break
            
            # Reconstruct 16-bit RGB565 value (Little Endian: LSB first, then MSB)
            lsb = rgb565_bytes[i]
            msb = rgb565_bytes[i + 1]
            rgb565 = (msb << 8) | lsb

            # Extract R, G, B components
            r5 = (rgb565 >> 11) & 0x1F
            g6 = (rgb565 >> 5) & 0x3F
            b5 = (rgb565 >> 0) & 0x1F

            # Scale to 8-bit (approximate, by shifting and replicating bits)
            r8 = (r5 << 3) | (r5 >> 2) # 5-bit to 8-bit: RRRRR -> RRRRR000 | 000RRR
            g8 = (g6 << 2) | (g6 >> 4) # 6-bit to 8-bit: GGGGGG -> GGGGGG00 | 00GGGG
            b8 = (b5 << 3) | (b5 >> 2) # 5-bit to 8-bit: BBBBB -> BBBBB000 | 000BBBBB

            rgb888_pixels.append((r8, g8, b8))
        return rgb888_pixels

    def display_frame(self, frame_index):
        if not self.rgb565_raw_data or self.image_width <= 0 or self.image_height <= 0:
            return

        if self.is_sequence:
            if not (0 <= frame_index < len(self.rgb565_raw_data)):
                return
            frame_bytes = self.rgb565_raw_data[frame_index]
        else:
            frame_bytes = self.rgb565_raw_data
            frame_index = 0 # Always 0 for single image

        rgb888_pixels = self.convert_rgb565_to_rgb888(frame_bytes)

        # Create a new PIL Image from the RGB888 pixel data
        try:
            # Pillow expects a flat list of pixel values (R, G, B, R, G, B, ...)
            # frombytes expects bytes, so we convert the list of tuples to a flat byte string
            flat_pixels = [val for pixel in rgb888_pixels for val in pixel]
            self.current_display_image = Image.frombytes('RGB', (self.image_width, self.image_height), bytes(flat_pixels))
        except ValueError as e:
            messagebox.showerror("Image Reconstruction Error", 
                                 f"Could not reconstruct image. Check width/height or data integrity. Error: {e}\n"
                                 f"Expected pixels: {self.image_width * self.image_height}, Got: {len(rgb888_pixels)}")
            self.reset_ui_state()
            return

        self.current_frame_index = frame_index
        self.draw_image_on_canvas()
        self.update_frame_label()
        # Removed: self.frame_slider.set(self.current_frame_index) to prevent recursion

    def draw_image_on_canvas(self):
        self.display_canvas.delete("all")
        if not self.current_display_image:
            return

        canvas_width = self.display_canvas.winfo_width()
        canvas_height = self.display_canvas.winfo_height()

        # Calculate aspect ratios
        image_aspect = self.image_width / self.image_height
        canvas_aspect = canvas_width / canvas_height

        # Determine scaling factor to fit image within canvas while maintaining aspect ratio
        if image_aspect > canvas_aspect:
            # Image is wider than canvas, fit by width
            display_width = canvas_width
            display_height = int(canvas_width / image_aspect)
        else:
            # Image is taller than canvas, fit by height
            display_height = canvas_height
            display_width = int(canvas_height * image_aspect)

        # Resize image for display
        resized_image = self.current_display_image.resize((display_width, display_height), Image.LANCZOS)
        self.display_image_tk = ImageTk.PhotoImage(resized_image)

        # Center the image on the canvas
        x_pos = (canvas_width - display_width) // 2
        y_pos = (canvas_height - display_height) // 2

        self.display_canvas.create_image(x_pos, y_pos, anchor=tk.NW, image=self.display_image_tk)

    def update_frame_label(self):
        if self.is_sequence and self.rgb565_raw_data:
            self.frame_label.config(text=f"Frame: {self.current_frame_index + 1}/{len(self.rgb565_raw_data)}")
            self.set_sequence_controls_state(True)
        else:
            self.frame_label.config(text="Frame: 1/1")
            self.set_sequence_controls_state(False)

    def set_sequence_controls_state(self, enabled):
        state = tk.NORMAL if enabled else tk.DISABLED
        self.prev_frame_button.config(state=state)
        self.next_frame_button.config(state=state)
        self.play_button.config(state=state)
        # Stop button state is managed by play/stop functions
        self.frame_slider.config(state=state)

    def play_sequence(self):
        if not self.is_sequence or not self.rgb565_raw_data:
            return

        try:
            self.fps = max(1, int(self.fps_entry.get())) # Ensure FPS is at least 1
            self.fps_entry.delete(0, tk.END)
            self.fps_entry.insert(0, str(self.fps))
        except ValueError:
            messagebox.showerror("Invalid FPS", "Please enter a valid integer for FPS.")
            return

        self.stop_sequence() # Stop any existing playback
        self.play_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.prev_frame_button.config(state=tk.DISABLED)
        self.next_frame_button.config(state=tk.DISABLED)
        self.frame_slider.config(state=tk.DISABLED)
        
        self._animate_frame()

    def _animate_frame(self):
        if self.current_frame_index < len(self.rgb565_raw_data) - 1:
            self.current_frame_index += 1
        else:
            self.current_frame_index = 0 # Loop back to start

        self.display_frame(self.current_frame_index)
        
        # Schedule the next frame
        delay_ms = int(1000 / self.fps)
        self.playback_id = self.root.after(delay_ms, self._animate_frame)

    def stop_sequence(self):
        if self.playback_id:
            self.root.after_cancel(self.playback_id)
            self.playback_id = None
        self.play_button.config(state=tk.NORMAL if self.is_sequence else tk.DISABLED)
        self.stop_button.config(state=tk.DISABLED)
        self.set_sequence_controls_state(self.is_sequence) # Re-enable nav buttons/slider

    def next_frame(self):
        self.stop_sequence() # Stop playback if active
        if self.is_sequence and self.current_frame_index < len(self.rgb565_raw_data) - 1:
            self.display_frame(self.current_frame_index + 1)
        elif not self.is_sequence and self.rgb565_raw_data: # Single image case
            self.display_frame(0) # Re-display current (only) frame
        self.frame_slider.set(self.current_frame_index)

    def prev_frame(self):
        self.stop_sequence() # Stop playback if active
        if self.is_sequence and self.current_frame_index > 0:
            self.display_frame(self.current_frame_index - 1)
        elif not self.is_sequence and self.rgb565_raw_data: # Single image case
            self.display_frame(0) # Re-display current (only) frame
        self.frame_slider.set(self.current_frame_index)

    def on_frame_slider_change(self, value):
        self.stop_sequence() # Stop playback when slider is used
        self.display_frame(int(float(value)))


# Main application entry point
if __name__ == "__main__":
    root = tk.Tk()
    app = RGB565ViewerApp(root)
    root.mainloop()
