import tkinter as tk
from tkinter import messagebox, simpledialog
import json
import os
import random
from PIL import Image, ImageTk, Image
import threading
import pygame
import math
import time
import sys

# ---------- ROBUST PYGAME.MIXER INIT & HELPERS ----------
def init_mixer():
    try:
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=4096)
        print("pygame.mixer initialized:", pygame.mixer.get_init())
    except Exception as e:
        print("pygame.mixer.init() error:", e)
        return False
    return True

mixer_ready = init_mixer()

def resolve_path(filename):
    base = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
    return os.path.join(base, filename)

def _play_sfx_sound(path, volume=1.0):
    """Play a short SFX using Sound (WAV/OGG preferred)."""
    try:
        snd = pygame.mixer.Sound(path)
        snd.set_volume(volume)
        chan = pygame.mixer.find_channel()
        if chan:
            chan.play(snd)
        else:
            snd.play()
        return True
    except Exception as e:
        print(f"_play_sfx_sound failed for {path}: {e}")
        return False

def _play_sfx_via_music(path, volume=1.0, on_finished_bg=None):
    def _thread():
        try:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(volume)
            pygame.mixer.music.play(0)
            while pygame.mixer.music.get_busy():
                time.sleep(0.05)
        except Exception as e:
            print(f"_play_sfx_via_music error for {path}: {e}")
        finally:
            if on_finished_bg:
                try:
                    on_finished_bg()
                except Exception as e:
                    print("on_finished_bg() error:", e)
    threading.Thread(target=_thread, daemon=True).start()

_BG_MUSIC = {"file": None, "volume": 0.5, "loops": -1}

def play_background_music(filename="Sakura-Girl-Cat-Walk-chosic.com_.mp3", volume=0.45, loops=-1):
    if not mixer_ready:
        print("Mixer not ready — cannot play background music.")
        return False
    path = resolve_path(filename)
    if not os.path.exists(path):
        print("Background music file not found at:", path)
        return False
    try:
        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(volume)
        pygame.mixer.music.play(loops)
        _BG_MUSIC["file"] = filename
        _BG_MUSIC["volume"] = volume
        _BG_MUSIC["loops"] = loops
        print("Background music started:", path)
        return True
    except Exception as e:
        print("Background music error:", e)
        return False

def stop_background_music():
    try:
        pygame.mixer.music.stop()
    except Exception as e:
        print("Error stopping background music:", e)

def _restore_background_music():
    f = _BG_MUSIC.get("file")
    if not f:
        return
    try:
        play_background_music(f, volume=_BG_MUSIC.get("volume", 0.45), loops=_BG_MUSIC.get("loops", -1))
    except Exception as e:
        print("Failed to restore background music:", e)

def play_sound(file, volume=1.0):
    if not mixer_ready:
        print("Mixer not ready — cannot play:", file)
        return False

    path = resolve_path(file)
    if not os.path.exists(path):
        print("SFX file not found:", path)
        return False

    ext = os.path.splitext(path)[1].lower()
    if ext in (".wav", ".ogg"):
        ok = _play_sfx_sound(path, volume=volume)
        if not ok:
            print("Failed to play SFX via Sound for", path)
        return ok
    else:
        ok = _play_sfx_sound(path, volume=volume)
        if ok:
            return True
        else:
            _play_sfx_via_music(path, volume=volume, on_finished_bg=_restore_background_music)
            return True

# ---------- CUSTOM NAME DIALOG ----------
class TopNameDialog:
    def __init__(self, parent, title="Enter Name"):
        self.top = tk.Toplevel(parent)
        self.top.title(title)
        self.top.resizable(False, False)
        dialog_w, dialog_h = 300, 150
        parent.update_idletasks()

        root_x = parent.winfo_rootx()
        root_w = parent.winfo_width()
        x = root_x + (root_w - dialog_w) // 2
        y = parent.winfo_rooty() + 120

        self.top.geometry(f"{dialog_w}x{dialog_h}+{x}+{y}")
        self.top.transient(parent)
        self.top.grab_set()

        tk.Label(self.top, text="Enter your name:", font=("Arial", 12)).pack(pady=10)
        self.entry = tk.Entry(self.top, font=("Arial", 16), justify="center")
        self.entry.pack(pady=5)
        self.entry.focus()

        btn_frame = tk.Frame(self.top)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="OK", font=("Arial", 12, "bold"),
                  command=self.submit).pack(side="left", padx=10)
        tk.Button(btn_frame, text="Cancel", font=("Arial", 12, "bold"),
                  command=self.cancel).pack(side="left", padx=10)

        self.result = None
        parent.wait_window(self.top)

    def submit(self):
        self.result = self.entry.get().strip()
        self.top.destroy()

    def cancel(self):
        self.result = None
        self.top.destroy()

# ---------- Word ADT ----------
class Word:
    def __init__(self, term, definition):
        self.term = term.lower()
        self.definition = definition

# ---------- GuessMe ADT ----------
class GuessMe:
    def __init__(self, word_obj, max_lives=8):
        self.word_obj = word_obj
        self.max_lives = max_lives
        self.lives = max_lives
        self.display_word = [ch if ch == " " else "_" for ch in word_obj.term]
        self.guessed_letters = []

    def guess_letter(self, letter):
        letter = letter.lower()
        if letter in self.guessed_letters:
            return f"You already guessed '{letter}'."
        self.guessed_letters.append(letter)

        if letter in self.word_obj.term:
            for i, ch in enumerate(self.word_obj.term):
                if ch == letter:
                    self.display_word[i] = letter
            return "Correct"
        else:
            self.lives -= 1
            return "Wrong"

    def is_won(self):
        return "_" not in self.display_word

    def is_lost(self):
        return self.lives <= 0

# ---------- Player ADT ----------
class Player:
    def __init__(self, name="Player"):
        self.name = name
        self.current_score = 0
        self.total_score = 0

    def add_score(self, pts):
        self.current_score += pts
        self.total_score += pts

    def reset_current_score(self):
        self.current_score = 0

# ---------- HintManager ----------
class HintManager:
    def __init__(self, word_obj, max_hints=3):
        self.word_obj = word_obj
        self.max_hints = max_hints
        self.hints_used = 0
        letters = [l for l in list(dict.fromkeys(word_obj.term)) if l != " "]
        random.shuffle(letters)
        self.hints = [f"Try the letter '{l}'." for l in letters[:max_hints]]

    def get_hint(self):
        if self.hints_used < self.max_hints:
            hint = self.hints[self.hints_used]
            self.hints_used += 1
            return hint
        return "No more hints left!"

# ---------- ScoreManager ----------
class ScoreManager:
    FILE_PATH = "highscore.json"

    @staticmethod
    def load_highscore():
        if os.path.exists(ScoreManager.FILE_PATH):
            try:
                with open(ScoreManager.FILE_PATH, "r") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"name": "None", "score": 0}

    @staticmethod
    def save_highscore(name, score):
        high = ScoreManager.load_highscore()
        if score > high.get("score", 0):
            with open(ScoreManager.FILE_PATH, "w") as f:
                json.dump({"name": name, "score": score}, f)
            return True
        return False



# ---------- GUI ----------
class GuessMeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Word Guessing Game 🎮")

        play_background_music("Sakura-Girl-Cat-Walk-chosic.com_.mp3", volume=0.4, loops=-1)

        self.root.geometry("600x700")
        self.root.resizable(False, False)
        self.root.configure(bg="#ffb3d9")
        self.root.bind("<Return>", self.enter_key_pressed)

        # Floating background (behind widgets)
        self.particle_canvas = tk.Canvas(root, width=600, height=700, bg="#ffb3d9", highlightthickness=0)
        self.particle_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self._particles = []
        for _ in range(25):
            x = random.randint(0, 600)
            y = random.randint(0, 700)
            size = random.randint(3, 7)
            speed = random.uniform(0.3, 1.2)
            p = self.particle_canvas.create_oval(x, y, x + size, y + size, fill="#001f4d", outline="")
            self._particles.append((p, speed))

        def animate_particles():
            if not self.particle_canvas.winfo_exists():
                return
            for p, speed in self._particles:
                try:
                    self.particle_canvas.move(p, 0, -speed)
                    coords = self.particle_canvas.coords(p)
                    if not coords:
                        continue
                    if coords[1] < -10:
                        x = random.randint(0, 600)
                        self.particle_canvas.coords(p, x, 720, x + 5, 725)
                except Exception:
                    pass
            root.after(50, animate_particles)

        animate_particles()
        # ---------- BACK BUTTON ----------
        back_btn = tk.Button(root, text="⮜  Back", font=("Arial", 10, "bold"),
                             bg="#FF85AC", fg="white",
                             command=self.return_to_home)
        back_btn.place(relx=1.0, rely=1.0, anchor="se", x=-10, y=-10)

        # Word list
        self.word_list = {
            "computer": "An electronic device that processes and stores data.",
            "python": "A widely used programming language.",
            "internet": "A global network.",
            "keyboard": "An input device.",
            "mouse": "A pointing device.",
            "monitor": "A display screen.",
            "printer": "Creates physical document copies.",
            "algorithm": "Step-by-step problem solving process.",
            "database": "Organized data storage.",
            "network": "Interconnected devices.",
            "debug": "Finding and fixing code errors.",
            "function": "Reusable block of code.",
            "variable": "A storage location in code.",
            "loop": "A repeating structure.",
            "array": "Ordered collection of items.",
            "binary": "0 and 1 system.",
            "syntax": "Rules of a programming language.",
            "compiler": "Translates code to machine code.",
            "framework": "Prebuilt structure for development.",
            "encryption": "Converting data to coded format.",
            "hardware": "Physical parts of a computer such as keyboard, mouse, monitor, or CPU.",
            "software": "Programs or applications that tell the computer what to do.",
            "processor": "The brain of the computer that carries out instructions.",
            "memory": "Temporary storage that helps a computer run programs quickly.",
            "storage": "Where files, programs, and data are permanently saved.",
            "cybersecurity": "Protection of computers and systems from hacking or unauthorized access.",
            "malware": "Harmful software such as viruses, worms, or spyware.",
            "firewall": "A security system that controls internet traffic to protect a computer.",
            "mainframe": "Very powerful, expensive computer that supports thousands of connected users.",
            "programming": "Writing instructions that computers can understand and execute.",

            # multi-word pool (rounds 6+)
            "Operating System": "The software that supports a computer's basic functions, such as scheduling tasks, executing applications, and controlling peripherals.",
            "Computer Hardware": "Physical parts of a computer, like CPU, keyboard, and monitor.",
            "Software Application": "Programs that perform tasks for users (e.g., games, browsers).",
            "Programming Language": "A set of rules used to write instructions for computers (e.g., Python, Java).",
            "Data Structure": "A way to organize and store data (e.g., arrays, lists).",
            "Algorithm Design": "Planning the step-by-step process to solve a problem.",
            "Variable Declaration": "Introduction of a variable's name, its type, and optionally an initial value.",
            "Function Call": "An expression that passes control and arguments to a function.",
            "Memory Address": "A unique location in the computer’s memory.",
            "Input Device": "Hardware used to enter data into a computer (e.g., keyboard).",
            "Output Device": "Hardware that presents data from a computer (e.g., monitor).",
            "Database Query": "A request to retrieve or modify data in a database.",
            "File System": "The method for storing and organizing files on a device.",
            "Network Protocol": "A set of rules for formatting data so that all connected devices can process it.",
            "User Interface": "The part of a program the user interacts with (buttons, menus, etc.).",
            "Debugging Process": "Process of finding and fixing errors in software.",
            "Cloud Storage": "Saving files on online servers instead of a local device.",
            "Internet Browser": "Software used to access websites (e.g., Chrome, Firefox).",
            "Mobile Application": "Software designed for smartphones or tablets.",
            "System Unit": "The main body of a desktop computer containing key components.",
            "Machine Learning": "A field where computers learn patterns from data.",
            "Artificial Intelligence": "Technology that makes computers simulate human thinking.",
            "Syntax Error": "Occurs when code violates the grammar rules of the programming language.",
            "Runtime Error": "An error that happens while the program is running, causing it to stop unexpectedly.",
        }

        items = list(self.word_list.items())
        self.single_word_items = [(k, v) for k, v in items if " " not in k]
        self.two_word_items = [(k, v) for k, v in items if " " in k]
        random.shuffle(self.single_word_items)
        random.shuffle(self.two_word_items)

        self.round_limit = 10
        self.played_count = 0
        self.player = Player()
        self.highscore = ScoreManager.load_highscore()
        self.remaining_lives = 8

        # Start first word (must occur before creating widgets that rely on self.game)
        self.start_new_word()

        # UI widgets
        tk.Label(root, text="Guess Me", font=("Arial", 20, "bold")).pack(pady=10)

        self.highscore_label = tk.Label(
            root,
            text=f"🏆 High Score: {self.highscore['name']} - {self.highscore['score']}",
            font=("Arial", 12),
            fg="purple",
            bg="#ffb3d9"
        )
        self.highscore_label.pack(pady=5)

        self.round_label = tk.Label(root, text=f"Round: {self.played_count + 1}/{self.round_limit}", font=("Arial", 12), bg="#ffb3d9")
        self.round_label.pack(pady=5)

        self.definition_label = tk.Label(
            root,
            text=f"Clue: {self.word.definition}",
            font=("Comic Sans MS", 14, "italic"),
            wraplength=550,
            justify="left",
            bg="#ffb3d9",
            fg="Black"
        )
        self.definition_label.pack(pady=5)

        self.word_label = tk.Label(root, text=" ".join(self.game.display_word), font=("Arial", 22), bg="#ffb3d9")
        self.word_label.pack(pady=10)

        self.score_label = tk.Label(root, text=f"Score: {self.player.current_score}", font=("Arial", 12),
                                    fg="blue", bg="#ffb3d9")
        self.score_label.pack(pady=5)

        self.lives_label = tk.Label(root, text=f"Lives: {self.game.lives}", font=("Arial", 12), bg="#ffb3d9")
        self.lives_label.pack(pady=5)

        # Life images (defensive)
        self.life_images = []
        for i in range(0, self.game.max_lives + 1):
            try:
                img = Image.open(f"life{i}.png").resize((120, 120))
                self.life_images.append(ImageTk.PhotoImage(img))
            except Exception:
                placeholder = Image.new("RGBA", (120, 120), (240, 248, 255, 0))
                self.life_images.append(ImageTk.PhotoImage(placeholder))

        self.life_image_label = tk.Label(root, image=self.life_images[0], bg="#ffb3d9")
        self.life_image_label.pack(pady=5)

        self.entry = tk.Entry(root, font=("Arial", 16), justify="center")
        self.entry.pack(pady=10)

        self.message_label = tk.Label(root, text="", font=("Arial", 11), wraplength=550, justify="center",
                                      bg="#ffb3d9")
        self.message_label.pack(pady=5)

        self.animated_message_label = tk.Label(root, text="", font=("Arial", 11), wraplength=550, justify="center",
                                               bg="#ffb3d9")
        self.animated_message_label.place_forget()

        # Buttons
        button_row = tk.Frame(root, bg="#ffb3d9")
        button_row.pack(pady=5)

        self.guess_button = tk.Button(button_row, text="Guess", font=("Arial", 12, "bold"),
                                      command=self.make_guess, bg="#4CAF50", fg="white")
        self.guess_button.pack(side="left", padx=10)

        self.hint_button = tk.Button(button_row, text="Get Hint", font=("Arial", 12, "bold"),
                                     command=self.get_hint, bg="purple", fg="white")
        self.hint_button.pack(side="left", padx=10)

        # Hover effects
        def hover_in_green(event):
            try:
                event.widget.config(bg="#388E3C")
            except Exception:
                pass
        def hover_out_green(event):
            try:
                event.widget.config(bg="#4CAF50")
            except Exception:
                pass
        def hover_in_orange(event):
            try:
                event.widget.config(bg="#e68900")
            except Exception:
                pass
        def hover_out_orange(event):
            try:
                event.widget.config(bg="#FF9800")
            except Exception:
                pass

        self.guess_button.bind("<Enter>", hover_in_green)
        self.guess_button.bind("<Leave>", hover_out_green)
        self.hint_button.bind("<Enter>", hover_in_orange)
        self.hint_button.bind("<Leave>", hover_out_orange)

        # Entry glow & Word pulse
        self._glow_state = [0]
        def glow_effect():
            if not hasattr(self, "entry") or not self.entry.winfo_exists():
                root.after(120, glow_effect)
                return
            self._glow_state[0] += 1
            c = 180 + int(50 * math.sin(self._glow_state[0] * 0.15))
            color = f"#{c:02x}{c:02x}ff"
            try:
                self.entry.config(highlightthickness=2, highlightbackground=color)
            except Exception:
                pass
            root.after(80, glow_effect)

        self._pulse_state = [0]
        def pulse_word():
            if not hasattr(self, "word_label") or not self.word_label.winfo_exists():
                root.after(120, pulse_word)
                return
            self._pulse_state[0] += 1
            size = 22 + int(2 * math.sin(self._pulse_state[0] * 0.2))
            try:
                self.word_label.config(font=("Arial", size, "bold"))
            except Exception:
                pass
            root.after(70, pulse_word)

        root.after(200, glow_effect)
        root.after(200, pulse_word)

    # ---------- Helper Methods ----------
    def update_life_image(self):
        wrong = self.game.max_lives - self.game.lives
        idx = max(0, min(wrong, len(self.life_images) - 1))
        self.life_image_label.config(image=self.life_images[idx])

    def enter_key_pressed(self, _):
        if self.guess_button["state"] == tk.NORMAL:
            self.make_guess()

    # ---------- Start New Word ----------
    def start_new_word(self):
        current_round = self.played_count + 1  # upcoming round number

        if current_round <= 5:
            pool = self.single_word_items
            refill = [(k, v) for k, v in self.word_list.items() if " " not in k]
        else:
            pool = self.two_word_items
            refill = [(k, v) for k, v in self.word_list.items() if " " in k]

        if not pool:
            pool.extend(refill)
            random.shuffle(pool)

        word, definition = pool.pop()
        self.word = Word(word, definition)
        self.game = GuessMe(self.word, max_lives=8)
        self.game.lives = self.remaining_lives
        self.hint_manager = HintManager(self.word)

        try:
            self.definition_label.config(text=f"Clue: {definition}")
        except Exception:
            pass
        try:
            self.word_label.config(text=" ".join(self.game.display_word))
        except Exception:
            pass
        try:
            self.lives_label.config(text=f"Lives: {self.game.lives}")
        except Exception:
            pass
        try:
            self.message_label.config(text="")
        except Exception:
            pass
        try:
            self.score_label.config(text=f"Score: {self.player.current_score}")
        except Exception:
            pass

    # ---------- Make Guess ----------
    def make_guess(self):
        if self.game.is_lost():
            self.finish_game()
            return

        letter = self.entry.get().lower().strip()
        self.entry.delete(0, tk.END)

        if len(letter) != 1 or not letter.isalpha():
            self.message_label.config(text="Enter a single letter.", fg="red")
            return

        old_display = self.game.display_word.copy()
        msg = self.game.guess_letter(letter)

        self.word_label.config(text=" ".join(self.game.display_word))
        self.lives_label.config(text=f"Lives: {self.game.lives}")
        self.update_life_image()

        # Add score
        new_points = sum(1 for o, n in zip(old_display, self.game.display_word) if o == "_" and n != "_")
        self.player.add_score(new_points)
        self.score_label.config(text=f"Score: {self.player.current_score}")

        # Messages + sound
        if msg == "Correct":
            play_sound("correct.wav")
            pt_word = "pt" if new_points == 1 else "pts"
            msg_text = f"✅ {letter} is correct! (+{new_points} {pt_word})"
            self.message_label.config(text=msg_text, fg="green")
        elif "already" in msg:
            self.message_label.config(text=msg, fg="orange")
        else:
            play_sound("wrong.wav")
            msg_text = f"❌ {letter} is wrong!"
            self.message_label.config(text=msg_text, fg="red")

        self.remaining_lives = self.game.lives

        if self.game.is_won():
            win_text = f"🎉 Correct! The word was '{self.word.term}'"
            self.message_label.config(text=win_text, fg="green")

            # Increment round here (a completed round)
            self.played_count += 1
            self.round_label.config(text=f"Round: {self.played_count}/{self.round_limit}")

            # Custom popup with "Next Word" button
            popup = tk.Toplevel(self.root)
            popup.title("You Got the Word!")
            popup.resizable(False, False)
            popup.configure(bg="#ffe6f2")

            popup_w, popup_h = 350, 180
            self.root.update_idletasks()
            x = self.root.winfo_rootx() + (self.root.winfo_width() - popup_w) // 2
            y = self.root.winfo_rooty() + (self.root.winfo_height() - popup_h) // 2
            popup.geometry(f"{popup_w}x{popup_h}+{x}+{y}")

            tk.Label(popup, text=f"🎉 Congratulations! You guessed\n'{self.word.term}' correctly!",
                     font=("Arial", 14, "bold"), bg="#ffe6f2", fg="#cc0066", justify="center").pack(pady=20)

            tk.Button(popup, text="Next Word", font=("Arial", 12, "bold"),
                      bg="#4CAF50", fg="white", width=12,
                      command=lambda: [popup.destroy(), self.play_next()]).pack(pady=5)


        elif self.game.is_lost():
            lose_text = f"💀 You lost! The word was '{self.word.term}'"
            self.message_label.config(text=lose_text, fg="red")
            self.finish_game()

    def get_hint(self):
        hint = self.hint_manager.get_hint()
        self.message_label.config(text=f"💡 {hint}", fg="orange")

    # ---------- End Round ----------
    def end_round(self):
        self.guess_button.config(state=tk.DISABLED)
        self.hint_button.config(state=tk.DISABLED)

        if self.played_count >= self.round_limit:
            self.finish_game()

    # ---------- Next Word ----------
    def play_next(self):
        if self.played_count >= self.round_limit:
            self.finish_game()
            return

        # Start next word
        self.start_new_word()

        # Update the existing top round_label (NO increment here)
        try:
            self.round_label.config(text=f"Round: {self.played_count + 1}/{self.round_limit}")
        except Exception:
            pass

        # Update widgets to reflect the new word
        try:
            self.word_label.config(text=" ".join(self.game.display_word))
            self.definition_label.config(text=f"Clue: {self.word.definition}")
            self.lives_label.config(text=f"Lives: {self.game.lives}")
            self.update_life_image()
            self.message_label.config(text="")
            self.guess_button.config(state=tk.NORMAL)
            self.hhint_button.config(state=tk.NORMAL)
        except Exception:
            pass

    # ---------- FINISH GAME ----------
    def finish_game(self):
        high = ScoreManager.load_highscore()
        final_score = self.player.current_score

        if final_score > high.get("score", 0):
            play_sound("New-high-score-sound-effect.mp3")
            dialog = TopNameDialog(self.root, "New High Score!")
            name = dialog.result or "Player"
            self.player.name = name
            ScoreManager.save_highscore(name, final_score)
            self.highscore = ScoreManager.load_highscore()
            try:
                self.highscore_label.config(text=f"🏆 High Score: {self.highscore['name']} - {self.highscore['score']}")
            except Exception:
                pass
            self.show_try_again_quit()
        else:
            messagebox.showinfo("Game Over", f"Your final score: {final_score}")
            self.show_try_again_quit()

    # ---------- SHOW TRY AGAIN / QUIT ----------
    def show_try_again_quit(self):
        win = tk.Toplevel(self.root)
        win.title("End Game")
        win.resizable(False, False)
        win.configure(bg="#ffe6f2")

        popup_w, popup_h = 300, 200
        def center_popup():
            self.root.update_idletasks()
            win.update_idletasks()
            root_x = self.root.winfo_rootx()
            root_y = self.root.winfo_rooty()
            root_w = self.root.winfo_width()
            root_h = self.root.winfo_height()
            x = root_x + (root_w - popup_w) // 2
            y = root_y + (root_h - popup_h) // 2
            win.geometry(f"{popup_w}x{popup_h}+{x}+{y}")
        center_popup()

        tk.Label(win, text="Want to give it another try?", font=("Arial", 16, "bold"), bg="#ffe6f2", fg="#cc0066").pack(pady=15)

        try_again_btn = tk.Button(win, text="Try Again", font=("Comic Sans MS", 12, "bold"),
                                  bg="#ff66b3", fg="white", activebackground="#ff3385",
                                  width=12, command=lambda: [win.destroy(), self.restart_game()])
        try_again_btn.pack(pady=8)

        def quit_to_home():
            win.destroy()  # close popup only
            self.return_to_home()  # use the same function as the Back button

        quit_btn = tk.Button(
            win,
            text="Quit",
            font=("Arial", 12, "bold"),
            bg="#666666",
            fg="white",
            activebackground="#4d4d4d",
            width=12,
            command=quit_to_home  # <-- changed here
        )

        quit_btn.pack(pady=8)

    # ---------- RESTART GAME ----------
    def restart_game(self):
        self.player.current_score = 0
        self.remaining_lives = 8
        self.played_count = 0

        self.highscore = ScoreManager.load_highscore()
        try:
            self.highscore_label.config(text=f"🏆 High Score: {self.highscore['name']} - {self.highscore['score']}")
        except Exception:
            pass

        items = list(self.word_list.items())
        self.single_word_items = [(k, v) for k, v in items if " " not in k]
        self.two_word_items = [(k, v) for k, v in items if " " in k]
        random.shuffle(self.single_word_items)
        random.shuffle(self.two_word_items)

        self.round_label.config(text=f"Round: {self.played_count + 1}/{self.round_limit}")

        self.start_new_word()
        self.word_label.config(text=" ".join(self.game.display_word))
        self.definition_label.config(text=f"Clue: {self.word.definition}")
        self.lives_label.config(text=f"Lives: {self.game.lives}")
        self.update_life_image()
        self.score_label.config(text=f"Score: {self.player.current_score}")
        self.message_label.config(text="")

        self.guess_button.config(state=tk.NORMAL)
        self.hint_button.config(state=tk.NORMAL)

    # ---------- RETURN TO HOME ----------
    def return_to_home(self):
        # Stop music
        stop_background_music()

        # Remove only the game widgets
        for widget in self.root.winfo_children():
            widget.destroy()

        # Rebuild the ORIGINAL home page
        show_home_page(self.root)

        # Restart background music
        play_background_music("Sakura-Girl-Cat-Walk-chosic.com_.mp3", volume=0.4, loops=-1)

# ---------- CENTER WINDOW ----------
def center_window(window, width=600, height=700):
    sw = window.winfo_screenwidth()
    sh = window.winfo_screenheight()
    x = (sw // 2) - (width // 2)
    y = (sh // 2) - (height // 2)
    window.geometry(f"{width}x{height}+{x}+{y}")

# ---------- Instructions text ----------
INSTRUCTIONS_TEXT = """Instructions:

 🌟HOW TO PLAY?🌟

 🧩 THE HIDDEN WORD
    You'll see blank spaces — each one is a letter you must discover!
🔍 YOUR CLUE
    A helpful definition appears at the top. Use it to guess the word!
⌨️ GUESS A LETTER
    Type any letter, then press 'Guess' or hit Enter.
💚 CORRECT LETTER
    Correct letters pop into place and earn you points!
💔 INCORRECT LETTER
    Wrong guesses cost 1 life. You start with 8 lives.
💡 NEED HELP?
    You can use up to 3 hints per word.
🎉 WINNING A ROUND
    Reveal all letters to win and move on to the next word.
🏆 HIGH SCORE
    Beat the record to enter your name and claim victory!
🔁 PLAY AGAIN?
    Restart anytime or return to the home screen.
"""
# --- REPLACE your existing show_home_page(root) function with this ---
def show_home_page(root):
    # Destroy any existing widgets
    for widget in root.winfo_children():
        widget.destroy()

    home_frame = tk.Canvas(root, width=600, height=700, highlightthickness=0, bg="#ffb3d9")
    home_frame.pack(fill="both", expand=True)

    # background gradient lines
    lines = []
    for i in range(700):
        r = int(180 + (255 - 180) * (i / 700))
        g = int(20 + (180 - 20) * (i / 700))
        b = int(90 + (255 - 90) * (i / 700))
        color = f"#{r:02x}{g:02x}{b:02x}"
        line_id = home_frame.create_line(0, i, 600, i, fill=color)
        lines.append(line_id)

    # floating particles (pink shades)
    particles = []
    for _ in range(30):
        x = random.randint(0, 600)
        y = random.randint(0, 700)
        size = random.randint(2, 6)
        color = random.choice(["#FFC0CB", "#FFB6C1", "#FFD1DC", "#FF69B4"])
        p = home_frame.create_oval(x, y, x + size, y + size, fill=color, outline="")
        speed = random.uniform(0.2, 0.8)
        particles.append({"id": p, "speed": speed, "size": size})

    def animate_particles():
        if not home_frame.winfo_exists():
            return
        for p in particles:
            try:
                home_frame.move(p["id"], 0, -p["speed"])
                coords = home_frame.coords(p["id"])
                if coords and coords[1] < -10:
                    x = random.randint(0, 600)
                    home_frame.coords(p["id"], x, 710, x + p["size"], 710 + p["size"])
            except Exception:
                pass
        root.after(60, animate_particles)

    animate_particles()

    # floating symbols (tech icons)
    symbols = ["💻", "🖱️", "⌨️", "🖥️", "🔧", "📂", "🔒", "🧩"]
    symbol_items = []
    for _ in range(25):
        x = random.randint(0, 600)
        y = random.randint(0, 700)
        sym = random.choice(symbols)
        size = random.randint(15, 30)
        item = home_frame.create_text(x, y, text=sym, font=("Arial", size), fill="#FFD1DC", tags="symbol")
        speed = random.uniform(0.1, 0.5)
        symbol_items.append({"id": item, "speed": speed, "size": size})

    def animate_symbols():
        if not home_frame.winfo_exists():
            return
        for sym in symbol_items:
            try:
                home_frame.move(sym["id"], 0, -sym["speed"])
                coords = home_frame.coords(sym["id"])
                if coords and coords[1] < -30:
                    x = random.randint(0, 600)
                    home_frame.coords(sym["id"], x, 720)
            except Exception:
                pass
        root.after(70, animate_symbols)

    animate_symbols()

    # sparkles that gently drift
    sparkles = []
    for _ in range(20):
        x = random.randint(0, 600)
        y = random.randint(0, 700)
        size = random.randint(2, 5)
        s = home_frame.create_oval(x, y, x + size, y + size, fill="white", outline="", tags="sparkle")
        sparkles.append({"id": s, "dx": random.choice([-0.3, 0, 0.3]), "dy": random.choice([-0.3, 0, 0.3])})

    def animate_sparkles():
        if not home_frame.winfo_exists():
            return
        for s in sparkles:
            try:
                home_frame.move(s["id"], s["dx"], s["dy"])
                coords = home_frame.coords(s["id"])
                if coords:
                    if coords[0] < 0 or coords[0] > 600:
                        s["dx"] *= -1
                    if coords[1] < 0 or coords[1] > 700:
                        s["dy"] *= -1
            except Exception:
                pass
        root.after(100, animate_sparkles)

    animate_sparkles()

    # Animated wavy title "Guess Me"
    title_phase = [0.0]   # use a mutable container so inner function can update it

    def animate_title_wave():
        if not home_frame.winfo_exists():
            return
        home_frame.delete("title_letter")
        text = "Guess Me"
        letter_spacing = 50
        total_width = (len(text) - 1) * letter_spacing
        start_x = (600 - total_width) // 2
        for i, char in enumerate(text):
            x = start_x + i * letter_spacing
            y = 130 + 15 * math.sin(title_phase[0] + i * 0.3)
            # create title letters with tag so we can delete/update them
            home_frame.create_text(x, y, text=char, font=("Arial", 50, "bold"),
                                   fill="#001F4D", tags="title_letter")
        title_phase[0] += 0.15
        root.after(50, animate_title_wave)

    animate_title_wave()

    # PLAY Button (center)
    circle_radius = 60
    cx, cy = 300, 400
    circle = home_frame.create_oval(cx - circle_radius, cy - circle_radius,
                                    cx + circle_radius, cy + circle_radius,
                                    fill="#B4145A", outline="white", width=4)

    triangle_size = 50
    triangle = home_frame.create_polygon(
        cx - triangle_size // 2, cy - triangle_size,
        cx - triangle_size // 2, cy + triangle_size,
        cx + triangle_size, cy,
        fill="#FF85AC"
    )

    play_text = home_frame.create_text(cx, cy, text="PLAY", font=("Arial", 30, "bold"), fill="black")

    def on_click(event):
        x, y = event.x, event.y
        if (x - cx) ** 2 + (y - cy) ** 2 <= circle_radius ** 2:
            stop_background_music()
            home_frame.destroy()
            GuessMeApp(root)

    home_frame.bind("<Button-1>", on_click)

    # Instructions Button (placed under play)
    instr_btn = tk.Button(root, text="Instructions", font=("Arial", 10, "bold"),
                          command=show_instructions, bg="#6A1B9A", fg="white")
    home_frame.create_window(cx, cy + circle_radius + 18, anchor="n", window=instr_btn)

    # Start / restart background music for home page
    bg_music_file = "Sakura-Girl-Cat-Walk-chosic.com_.mp3"
    play_background_music(bg_music_file, volume=0.4, loops=-1)

# --- REPLACE the play_next method body inside GuessMeApp with this corrected version ---
def play_next(self):
    if self.played_count >= self.round_limit:
        self.finish_game()
        return

    # Start next word
    self.start_new_word()

    # Increment played_count (it's a completed round count)
    self.played_count += 1

    # Update the existing round_label instead of creating a new label
    try:
        self.round_label.config(text=f"Round: {self.played_count}/{self.round_limit}")
    except Exception:
        pass

    # Update widgets to reflect the new word
    try:
        self.word_label.config(text=" ".join(self.game.display_word))
        self.definition_label.config(text=f"Clue: {self.word.definition}")
        self.lives_label.config(text=f"Lives: {self.game.lives}")
        self.update_life_image()
        self.message_label.config(text="")
        self.guess_button.config(state=tk.NORMAL)
        self.hint_button.config(state=tk.NORMAL)
    except Exception:
        pass

# ---------- RUN ----------
if __name__ == "__main__":
    root = tk.Tk()
    center_window(root)

    # HOME PAGE CANVAS
    home_frame = tk.Canvas(root, width=600, height=700, highlightthickness=0, bg="#ffb3d9")
    home_frame.pack(fill="both", expand=True)

    # background gradient lines
    lines = []
    for i in range(700):
        r = int(180 + (255 - 180) * (i / 700))
        g = int(20 + (180 - 20) * (i / 700))
        b = int(90 + (255 - 90) * (i / 700))
        color = f"#{r:02x}{g:02x}{b:02x}"
        line_id = home_frame.create_line(0, i, 600, i, fill=color)
        lines.append(line_id)

    particles = []
    for _ in range(30):
        x = random.randint(0, 600)
        y = random.randint(0, 700)
        size = random.randint(2, 6)
        color = random.choice(["#FFC0CB", "#FFB6C1", "#FFD1DC", "#FF69B4"])
        p = home_frame.create_oval(x, y, x + size, y + size, fill=color, outline="")
        speed = random.uniform(0.2, 0.8)
        particles.append({"id": p, "speed": speed, "size": size})

    def animate_particles():
        if not home_frame.winfo_exists():
            return
        for p in particles:
            home_frame.move(p["id"], 0, -p["speed"])
            coords = home_frame.coords(p["id"])
            if coords and coords[1] < -10:
                x = random.randint(0, 600)
                home_frame.coords(p["id"], x, 710, x + p["size"], 710 + p["size"])
        root.after(60, animate_particles)

    animate_particles()

    symbols = ["💻", "🖱️", "⌨️", "🖥️", "🔧", "📂", "🔒", "🧩"]
    symbol_items = []
    for _ in range(25):
        x = random.randint(0, 600)
        y = random.randint(0, 700)
        sym = random.choice(symbols)
        size = random.randint(15, 30)
        item = home_frame.create_text(x, y, text=sym, font=("Arial", size), fill="#FFD1DC", tags="symbol")
        speed = random.uniform(0.1, 0.5)
        symbol_items.append({"id": item, "speed": speed})

    def animate_symbols():
        if not home_frame.winfo_exists():
            return
        for sym in symbol_items:
            home_frame.move(sym["id"], 0, -sym["speed"])
            coords = home_frame.coords(sym["id"])
            if coords and coords[1] < -30:
                x = random.randint(0, 600)
                home_frame.coords(sym["id"], x, 720)
        root.after(70, animate_symbols)

    animate_symbols()

    sparkles = []
    for _ in range(20):
        x = random.randint(0, 600)
        y = random.randint(0, 700)
        size = random.randint(2, 5)
        s = home_frame.create_oval(x, y, x + size, y + size, fill="white", outline="", tags="sparkle")
        sparkles.append({"id": s, "dx": random.choice([-0.3, 0, 0.3]), "dy": random.choice([-0.3, 0, 0.3])})

    def animate_sparkles():
        if not home_frame.winfo_exists():
            return
        for s in sparkles:
            home_frame.move(s["id"], s["dx"], s["dy"])
            coords = home_frame.coords(s["id"])
            if coords:
                if coords[0] < 0 or coords[0] > 600:
                    s["dx"] *= -1
                if coords[1] < 0 or coords[1] > 700:
                    s["dy"] *= -1
        root.after(100, animate_sparkles)

    animate_sparkles()

    title_wave_phase = 0
    def animate_title_wave():
        nonlocal_title_wave = globals().get("title_wave_phase", 0)
        global title_wave_phase
        if not home_frame.winfo_exists():
            return
        home_frame.delete("title_letter")
        text = "Guess Me"
        letter_spacing = 50
        total_width = (len(text) - 1) * letter_spacing
        start_x = (600 - total_width) // 2
        for i, char in enumerate(text):
            x = start_x + i * letter_spacing
            y = 130 + 15 * math.sin(title_wave_phase + i * 0.3)
            home_frame.create_text(x, y, text=char, font=("Arial", 50, "bold"),
                                   fill="#001F4D", tags="title_letter")
        title_wave_phase += 0.15
        root.after(50, animate_title_wave)

    animate_title_wave()

    # PLAY Button
    circle_radius = 60
    cx, cy = 300, 400
    circle = home_frame.create_oval(cx - circle_radius, cy - circle_radius,
                                    cx + circle_radius, cy + circle_radius,
                                    fill="#B4145A", outline="white", width=4)

    triangle_size = 50
    triangle = home_frame.create_polygon(
        cx - triangle_size // 2, cy - triangle_size,
        cx - triangle_size // 2, cy + triangle_size,
        cx + triangle_size, cy,
        fill="#FF85AC"
    )

    play_text = home_frame.create_text(cx, cy, text="PLAY", font=("Arial", 30, "bold"), fill="black")

    def on_click(event):
        x, y = event.x, event.y
        if (x - cx) ** 2 + (y - cy) ** 2 <= circle_radius ** 2:
            stop_background_music()
            home_frame.destroy()
            app = GuessMeApp(root)

    home_frame.bind("<Button-1>", on_click)

    bg_music_file = "Sakura-Girl-Cat-Walk-chosic.com_.mp3"
    play_background_music(bg_music_file, volume=0.4, loops=-1)

    # ---------- Instructions popup function ----------
    def show_instructions():
        instr_win = tk.Toplevel(root)
        instr_win.title("Instructions")
        instr_win.resizable(False, False)
        w, h = 520, 420
        root.update_idletasks()
        x = root.winfo_rootx() + (root.winfo_width() - w) // 2
        y = root.winfo_rooty() + (root.winfo_height() - h) // 2
        instr_win.geometry(f"{w}x{h}+{x}+{y}")
        instr_win.transient(root)
        instr_win.grab_set()

        frame = tk.Frame(instr_win)
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        text_widget = tk.Text(frame, wrap="word", font=("Arial", 11), state="normal")
        text_widget.insert("1.0", INSTRUCTIONS_TEXT)
        text_widget.config(state="disabled")  # make read-only
        text_widget.pack(side="left", fill="both", expand=True)

        scrollbar = tk.Scrollbar(frame, command=text_widget.yview)
        scrollbar.pack(side="right", fill="y")
        text_widget.config(yscrollcommand=scrollbar.set)

        tk.Button(instr_win, text="Close", command=instr_win.destroy, font=("Arial", 11, "bold"),
                  bg="#FF85AC", fg="white").pack(pady=6)

    # Instructions Button (visible on home page)
    instr_btn = tk.Button(root, text="Instructions", font=("Arial", 10, "bold"),
                          command=show_instructions, bg="#6A1B9A", fg="white")
    # place the button onto the canvas BELOW the play button (centered under it)
    # cy + circle_radius + 18 positions it nicely under the play circle
    home_frame.create_window(cx, cy + circle_radius + 18, anchor="n", window=instr_btn)

    root.mainloop()
