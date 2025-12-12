
import socket
import threading
import json
import sys
import random
import time
from tkinter import *
from tkinter import messagebox

# Ağ Ayarları
HOST = "127.0.0.1"
PORT = 5555
CLIENT_MSG_SIZE = 4096

# Timer globals
move_timer = None
time_remaining = 8

# Oyun modları
is_local_game = False      
local_game_instance = None 
is_ai_game = False         
client_socket = None
my_symbol = None
game_over = False

# GUI globals
root = None
buttons = []
status_label = None


# AI fonksiyonu
def get_ai_move(board):
    """Basit AI: Rastgele boş bir kare seçer."""
    available_moves = [i for i, cell in enumerate(board) if cell is None]
    if available_moves:
        return random.choice(available_moves)
    return None

# Yerel oyun sınıfı
class LocalTicTacToe:
    def __init__(self):
        self.board = [None] * 9
        self.current_turn = 'X'

    def check_winner(self):
        winning_combinations = [
            (0, 1, 2), (3, 4, 5), (6, 7, 8),
            (0, 3, 6), (1, 4, 7), (2, 5, 8),
            (0, 4, 8), (2, 4, 6)
        ]
        for a, b, c in winning_combinations:
            if self.board[a] is not None and self.board[a] == self.board[b] == self.board[c]:
                return self.board[a]
        if all(cell is not None for cell in self.board):
            return "TIE"
        return None

    def make_local_move(self, position):
        if position < 0 or position >= 9:
            return False, "Geçersiz pozisyon."
        if self.board[position] is not None:
            return False, "Bu kare dolu."

        self.board[position] = self.current_turn
        winner = self.check_winner()
        # Sırayı değiştir
        self.current_turn = 'O' if self.current_turn == 'X' else 'X'
        return True, winner


# Timeout / Timer Mantığı
def ai_timeout_move():
    """AI'nin timeout sonrası hamlesini yapar."""
    global local_game_instance, game_over

    if game_over or local_game_instance is None:
        return

    ai_pos = get_ai_move(local_game_instance.board)
    if ai_pos is None:
        return

    success, result = local_game_instance.make_local_move(ai_pos)
    update_gui(local_game_instance.board, local_game_instance.current_turn)

    if result is not None:
    
        game_over = True
        if result == "TIE":
            msg = "BERABERLİK!"
        else:
            msg = f"{result} KAZANDI!"
        try:
            status_label.config(text=msg)
            messagebox.showinfo("Oyun Bitti", msg)
        except Exception:
            pass

def handle_timeout(turn_symbol=None):
    """
    turn_symbol: ağ modunda start_move_timer'dan gelen 'turn' bilgisi.
    Süre dolduğunda üç modu da burada işliyoruz: yerel, ai, ağ.
    """
    global is_local_game, is_ai_game, local_game_instance, client_socket, move_timer, game_over

    if game_over:
        return

    try:
        if move_timer:
            root.after_cancel(move_timer)
    except Exception:
        pass

    try:
        status_label.config(text="Süre doldu! Sıra diğer oyuncuya geçti.")
    except Exception:
        pass

    # Yerel mod
    if is_local_game:
        # Sırayı değiştir (local instance üzerinde)
        if local_game_instance:
            local_game_instance.current_turn = 'O' if local_game_instance.current_turn == 'X' else 'X'
            # GUI'yi güncelle; update_gui içinde timer yeniden başlayacak
            update_gui(local_game_instance.board, local_game_instance.current_turn)
        return

    # AI modu
    if is_ai_game:
        # Sırayı diğer oyuncuya geçir
        if local_game_instance:
            local_game_instance.current_turn = 'O' if local_game_instance.current_turn == 'X' else 'X'
            update_gui(local_game_instance.board, local_game_instance.current_turn)
            # Eğer sıra AI'da ise AI hamlesini tetikle
            if local_game_instance.current_turn == 'O':
                root.after(300, ai_timeout_move)
        return

    # Ağ modu 
    try:
        if client_socket:
            client_socket.send(json.dumps({"type": "TIMEOUT"}).encode('utf-8'))
    except Exception:
        pass

def start_move_timer(turn_symbol):
    """
    turn_symbol: 'X' veya 'O' (sunucudan gelen veya yerelden gelen)
    Bu fonksiyon GUI üzerinden her saniye geri sayım yapar ve 0'a gelince handle_timeout çağrılır.
    """
    global move_timer, time_remaining, is_local_game, is_ai_game, my_symbol, game_over


    try:
        if move_timer:
            root.after_cancel(move_timer)
    except Exception:
        pass
    move_timer = None

  
    time_remaining = 8

    def countdown():
        global time_remaining, move_timer, game_over

        if game_over:
            return

        # GUI'de kalan süre göster
        try:
            status_label.config(text=f"Kalan Süre: {time_remaining} sn")
        except Exception:
            pass

        if time_remaining <= 0:
            move_timer = None
            # timeout'ı ana thread üzerinde çalıştır
            root.after(0, lambda: handle_timeout(turn_symbol))
            return

        time_remaining -= 1
        move_timer = root.after(1000, countdown)

  
    # Yerel mod: timer başlatılır
    if is_local_game:
        countdown()
        return

    # AI mod:timer
    if is_ai_game:
        if local_game_instance and local_game_instance.current_turn == 'X':
            countdown()
        return

    # Ağ modu: timer
    if turn_symbol == my_symbol:
        countdown()

#GUI
def update_gui(board, turn_symbol):
    """Tahta ve durum etiketini günceller ve düğmeleri uygun şekilde etkinleştirir."""
    global status_label, is_local_game, is_ai_game, my_symbol

    if root is None or status_label is None:
        return

   
    for i in range(9):
        symbol = board[i] if board is not None else None
        fg_color = 'blue' if symbol == 'X' else 'red'
        if symbol is not None:
            buttons[i].config(text=symbol, state=DISABLED, fg=fg_color, bg='#EEEEEE')
        else:
            buttons[i].config(text="", state=DISABLED, bg='#FFFFFF')

    # Hangi düğmeleri etkinleştireceğimizin kontrolü
    can_human_move = False
    status_text = ""

    if turn_symbol in ('X', 'O'):
        if is_local_game or is_ai_game:
           
            if local_game_instance:
                current_human_symbol = local_game_instance.current_turn
            else:
                current_human_symbol = 'X'
            if is_ai_game and current_human_symbol == 'O':
                status_text = " Bilgisayarın hamlesi bekleniyor."
            else:
                can_human_move = True
                status_text = f" SIRA SİZDE: {current_human_symbol}"
        else:
            # ağ modu
            if turn_symbol == my_symbol:
                can_human_move = True
                status_text = f" SIRA SİZDE! ({my_symbol}) - Hamle yapın."
            else:
                status_text = f" Rakibinizin sırası bekleniyor ({turn_symbol})."

    elif turn_symbol is None:
        can_human_move = False

    # Düğmeleri etkinleştir
    if can_human_move:
        for i in range(9):
            if board[i] is None:
                buttons[i].config(state=NORMAL, bg='#D3D3D3')

    # Timer başlat / iptal
    try:
        if turn_symbol in ('X', 'O'):
            start_move_timer(turn_symbol)
        else:
            if move_timer:
                root.after_cancel(move_timer)
    except Exception:
        pass

    # Durum etiketini güncelle
    if status_text:
        try:
            status_label.config(text=status_text)
        except Exception:
            pass


# Buton tıklama
def button_click(position):
    global is_local_game, is_ai_game, local_game_instance, game_over

    # Ağ modunda değilsek diğer düğmelerin yönetimi update_gui aracılığıyla yapılır
    if game_over and (is_local_game or is_ai_game):
        messagebox.showinfo("Oyun Bitti", "Yeni oyun başlatın.")
        return

    # Yerel mod
    if is_local_game:
        success, result = local_game_instance.make_local_move(position)
        if success:
            update_gui(local_game_instance.board, local_game_instance.current_turn)
            if result is not None:
                # oyun bitti
                game_over = True
                if result == "TIE":
                    msg = "BERABERLİK! Oyun sona erdi."
                else:
                    msg = f"TEBRİKLER! {result} kazandı!"
                status_label.config(text=msg)
                messagebox.showinfo("Oyun Bitti", msg)
        else:
            messagebox.showwarning("Geçersiz Hamle", result)
            update_gui(local_game_instance.board, local_game_instance.current_turn)
        return

    # AI mod
    if is_ai_game:
        # İnsan X ise oynar
        if local_game_instance.current_turn != 'X':
            return

        success, result = local_game_instance.make_local_move(position)
        if success:
            update_gui(local_game_instance.board, local_game_instance.current_turn)
            if result is None:
                # AI hamlesi yap
                status_label.config(text="Bilgisayar düşünüyor...")
                root.update()
                time.sleep(0.5)
                ai_pos = get_ai_move(local_game_instance.board)
                if ai_pos is not None:
                    success_ai, result_ai = local_game_instance.make_local_move(ai_pos)
                    update_gui(local_game_instance.board, local_game_instance.current_turn)
                    if result_ai is not None:
                        game_over = True
                        if result_ai == "TIE":
                            msg = "BERABERLİK! Oyun sona erdi."
                        else:
                            msg = f"KAYBETTİNİZ! {result_ai} kazandı."
                        status_label.config(text=msg)
                        messagebox.showinfo("Oyun Bitti", msg)
            else:
                game_over = True
                if result == "TIE":
                    msg = "BERABERLİK! Oyun sona erdi."
                else:
                    msg = f"TEBRİKLER! {result} kazandı!"
                status_label.config(text=msg)
                messagebox.showinfo("Oyun Bitti", msg)
        else:
            messagebox.showwarning("Geçersiz Hamle", result)
            update_gui(local_game_instance.board, local_game_instance.current_turn)
        return

    # Ağ modu
    move_message = json.dumps({"type": "MOVE", "position": position})
    try:
        if client_socket:
            client_socket.send(move_message.encode('utf-8'))
            # hamleyi gönderince kendi timer'ımız iptal olur; server yeni durumu broadcast edecek
            try:
                if move_timer:
                    root.after_cancel(move_timer)
            except Exception:
                pass
    except socket.error as e:
        messagebox.showerror("Ağ Hatası", f"Hamle gönderilemedi: {e}")


# CIKIS
def on_closing():
    global game_over, client_socket

    if not messagebox.askokcancel("Çıkış", "Oyundan çıkmak istediğinizden emin misiniz?"):
        return

    game_over = True

   
    try:
        if move_timer:
            root.after_cancel(move_timer)
    except Exception:
        pass

    # Ağ modundaysa sunucuya EXIT mesajı gönder
    try:
        if client_socket:
            try:
                client_socket.send(json.dumps({"type": "EXIT"}).encode('utf-8'))
            except Exception:
                pass
            try:
                client_socket.close()
            except Exception:
                pass
    except Exception:
        pass

    try:
        root.destroy()
    except Exception:
        pass

    sys.exit(0)


# Veri alma
def receive_data():
    global my_symbol, game_over, client_socket
    while not game_over:
        try:
            data = client_socket.recv(CLIENT_MSG_SIZE).decode('utf-8')
            if not data:
                # bağlantı kapandı
                # GUI thread üzerinde uyarı göster
                def _warn():
                    messagebox.showerror("Bağlantı Hatası", "Sunucu bağlantıyı kesti.")
                try:
                    root.after(0, _warn)
                except Exception:
                    pass
                break

            message = json.loads(data)

          
            mtype = message.get("type")

            if mtype == "WAIT":
                try:
                    root.after(0, lambda: status_label.config(text=message.get("msg", "")))
                except Exception:
                    pass

            elif mtype == "START":
                my_symbol = message.get("symbol")
                def _start():
                    try:
                        root.title(f"Ağ Üzerinden XOX - Oyuncu: {my_symbol}")
                        messagebox.showinfo("Oyun Başladı", f"Oyun Başladı! Sembolünüz: {my_symbol}")
                        state = message.get("state", {})
                        update_gui(state.get("board", [None]*9), state.get("turn"))
                    except Exception:
                        pass
                root.after(0, _start)

            elif mtype in ("MOVE_MADE",):
                # sunucudan yeni durum geldi
                state = message.get("state", {})
                board = state.get("board", [None]*9)
                turn = state.get("turn")
                root.after(0, lambda b=board, t=turn: update_gui(b, t))

            elif mtype == "TIMEOUT":
                # sunucudan: rakibin süresi doldu, sıra size geçti 
                state = message.get("state", {})
                board = state.get("board", [None]*9)
                turn = state.get("turn")
                # update ve timer ana threadte
                def _on_timeout():
                    update_gui(board, turn)
               
                    try:
                        start_move_timer(turn)
                    except Exception:
                        pass
                root.after(0, _on_timeout)

            elif mtype == "GAME_OVER":
                state = message.get("state", {})
                board = state.get("board", [None]*9)
                result = message.get("result")
                def _game_over():
                    global game_over
                    game_over = True
                    update_gui(board, None)
                    try:
                        if move_timer:
                            root.after_cancel(move_timer)
                    except Exception:
                        pass
                    if result == "TIE":
                        msg = "BERABERLİK! Oyun sona erdi."
                    elif result == my_symbol:
                        msg = f"TEBRİKLER! {my_symbol} kazandı!"
                    else:
                        msg = f"KAYBETTİNİZ! {result} kazandı."
                    try:
                        messagebox.showinfo("Oyun Bitti", msg)
                        status_label.config(text=msg)
                    except Exception:
                        pass
                root.after(0, _game_over)

            elif mtype == "ERROR":
                state = message.get("state", {})
                board = state.get("board", [None]*9)
                turn = state.get("turn")
                def _error():
                    try:
                        messagebox.showwarning("Geçersiz Hamle", message.get("msg", "Geçersiz hamle"))
                        update_gui(board, turn)
                    except Exception:
                        pass
                root.after(0, _error)

            elif mtype == "EXIT":
                # rakip ayrıldı
                def _exit_notice():
                    try:
                        broadcast_msg = message.get("result", f"{message.get('symbol','?')} oyundan ayrıldı.")
                        messagebox.showinfo("Oyuncu Ayrıldı", broadcast_msg)
                        # Oyun sıfırlanabilir veya pencere kapatılabilir
                        update_gui(message.get("state", {}).get("board", [None]*9), None)
                    except Exception:
                        pass
                root.after(0, _exit_notice)

        except Exception as e:
            if not game_over:
                print(f"Veri alımı sırasında beklenmeyen hata: {e}")
            break

    try:
        if client_socket:
            client_socket.close()
    except Exception:
        pass
    try:
        if root:
            root.quit()
    except Exception:
        pass


# Mod başlatma fonk
def start_local_game():
    """yerel modu başlatır."""
    global is_local_game, is_ai_game, local_game_instance, game_over
    is_local_game = True
    is_ai_game = False
    game_over = False
    local_game_instance = LocalTicTacToe()
    root.title("XOX - Yerel 2 Oyuncu Modu")
    update_gui(local_game_instance.board, local_game_instance.current_turn)

def start_ai_game():
    """Bilgisayara karşı modu başlatır."""
    global is_local_game, is_ai_game, local_game_instance, game_over
    is_local_game = False
    is_ai_game = True
    game_over = False
    local_game_instance = LocalTicTacToe()
    root.title("XOX - Bilgisayara Karşı Mod (Siz: X)")
    update_gui(local_game_instance.board, local_game_instance.current_turn)

def start_network_game():
    """Ağ modunu başlatır (sunucuya bağlanır)."""
    global client_socket, game_over, is_local_game, is_ai_game
    is_local_game = False
    is_ai_game = False
    game_over = False

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client_socket.connect((HOST, PORT))
    except socket.error as e:
        messagebox.showerror("Bağlantı Hatası", f"Sunucuya bağlanılamadı: {e}")
        return

    # Ağ dinlemeyi başlat
    thread = threading.Thread(target=receive_data, daemon=True)
    thread.start()


# GUI oluşturma ve menü
def create_initial_gui_structure():
    global root, status_label, buttons
    root = Tk()
    root.title("XOX Oyun Modu Seçimi")
    root.resizable(False, False)

    status_label = Label(root, text="Mod Seçimi Bekleniyor...", bd=1, relief=SUNKEN, anchor=W,
                         font=("Arial", 14), height=2)
    status_label.pack(fill=X, padx=5, pady=5)

    board_frame = Frame(root)
    board_frame.pack(padx=10, pady=10)
    for i in range(9):
        btn = Button(board_frame, text="", font=('Arial', 36, 'bold'), height=2, width=4,
                     command=lambda i=i: button_click(i), state=DISABLED)
        btn.grid(row=i // 3, column=i % 3, padx=2, pady=2, sticky="nsew")
        buttons.append(btn)

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.update()

def launch_mode_selection_menu():
    menu_window = Toplevel(root)
    menu_window.title("Oyun Modu Seçin")
    menu_window.transient(root)
    menu_window.grab_set()

    Label(menu_window, text="Lütfen bir oyun modu seçin:", font=("Arial", 16)).pack(pady=10, padx=20)

    def on_selection(mode_func):
        menu_window.destroy()
        mode_func()

    Button(menu_window, text="Yerel (Hot-Seat) Mod", font=("Arial", 14),
           command=lambda: on_selection(start_local_game)).pack(pady=5, padx=20)

    Button(menu_window, text="Bilgisayara Karşı Mod (Siz X)", font=("Arial", 14),
           command=lambda: on_selection(start_ai_game)).pack(pady=5, padx=20)

    Button(menu_window, text="Ağ Üzerinden (Socket) Mod", font=("Arial", 14),
           command=lambda: on_selection(start_network_game)).pack(pady=5, padx=20)


if __name__ == "__main__":
    create_initial_gui_structure()
    launch_mode_selection_menu()
    root.mainloop()
