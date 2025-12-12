import socket
import threading
import json
import time

#sunucu ayarları
HOST = "127.0.0.1"
PORT = 5555
SERVER_MSG_SIZE = 4096


class TicTacToe:
    def __init__(self):
        self.board = [None] * 9
        self.current_turn = 'X'
        self.players = {}  # { 'X': connection, 'O': connection }

    def check_winner(self, board):
        winning_combinations = [
            (0, 1, 2), (3, 4, 5), (6, 7, 8),
            (0, 3, 6), (1, 4, 7), (2, 5, 8),
            (0, 4, 8), (2, 4, 6)
        ]
        for combo in winning_combinations:
            if board[combo[0]] == board[combo[1]] == board[combo[2]] and board[combo[0]] is not None:
                return board[combo[0]]
        
        if all(cell is not None for cell in board):
            return "TIE"
        
        return None

    def make_move(self, symbol, position):
        if self.current_turn != symbol or not (0 <= position < 9) or self.board[position] is not None:
            return False, "Geçersiz hamle veya sıra sizde değil."

        self.board[position] = symbol
        winner = self.check_winner(self.board)
        
        self.current_turn = 'O' if symbol == 'X' else 'X'
        return True, winner

    def get_game_state(self):
        return {
            "board": self.board,
            "turn": self.current_turn,
        }

game = TicTacToe()

def broadcast_game_state(event_type, result=None):
    """Oyun durumunu her iki oyuncuya da JSON formatında gönderir."""
    state = game.get_game_state()
    
    msg_x = {"type": event_type, "symbol": "X", "state": state, "result": result}
    msg_o = {"type": event_type, "symbol": "O", "state": state, "result": result}
    
    if 'X' in game.players:
        try:
            game.players['X'].send(json.dumps(msg_x).encode('utf-8'))
        except socket.error:
            print("[UYARI] X oyuncusuna gönderim hatası.")
    if 'O' in game.players:
        try:
            game.players['O'].send(json.dumps(msg_o).encode('utf-8'))
        except socket.error:
            print("[UYARI] O oyuncusuna gönderim hatası.")

def handle_client(conn, addr, player_symbol):
    """Her istemci bağlantısı için çalışan iş parçacığı fonksiyonu."""
    print(f"[BAĞLANDI] {addr} oyuncu {player_symbol} olarak bağlandı.")
    game.players[player_symbol] = conn

    try:
        # Oyuncu bekleniyorsa bekleme mesajı gönder
        if len(game.players) < 2:
            conn.send(json.dumps({"type": "WAIT", "msg": "Rakip bekleniyor..."}).encode('utf-8'))
            while len(game.players) < 2:
                time.sleep(0.5) # Rakip bağlanana kadar bekle
        
        if len(game.players) == 2:
            broadcast_game_state("START")

        while True:
            data = conn.recv(SERVER_MSG_SIZE).decode('utf-8')
            if not data:
                break

            message = json.loads(data)

      
            # HAMLE (MOVE)
            if message.get("type") == "MOVE":
                position = message.get("position")
                success, result = game.make_move(player_symbol, position)

                if success:
                    if result is None:
                        broadcast_game_state("MOVE_MADE")
                    else:
                        broadcast_game_state("GAME_OVER", result)
                else:
                    conn.send(json.dumps({
                        "type": "ERROR",
                        "msg": result,
                        "state": game.get_game_state()
                    }).encode('utf-8'))

        
            # sure bitti (TIMEOUT)
            elif message.get("type") == "TIMEOUT":
                print(f"[ZAMAN AŞIMI] {player_symbol} hamle süresini aşarak pas geçti.")

                game.current_turn = 'O' if player_symbol == 'X' else 'X'

                broadcast_game_state("TIMEOUT")

            elif message.get("type") == "EXIT":
                print(f"[OYUNCU ÇIKTI] {player_symbol} oyundan ayrıldı.")

                #oyuncuya bildir
                broadcast_game_state("EXIT", result=f"{player_symbol} oyundan ayrıldı.")

                break



    except Exception as e:
        print(f"[HATA] {addr} bağlantısı sırasında hata: {e}")
    finally:
        # Bağlantı kapandı veya hata oldu
        if player_symbol in game.players:
            del game.players[player_symbol]
        conn.close()
        print(f"[KAPANDI] {addr} ({player_symbol}) ayrıldı.")
        
        # Eğer bir oyuncu ayrılırsa, oyunu kapat
        if len(game.players) < 2 and not game.check_winner(game.board):
             print("[OYUN İPTAL] Bir oyuncu ayrıldığı için oyun sona erdi.")


def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        server.bind((HOST, PORT))
        server.listen(2)
        print(f"Sunucu {HOST}:{PORT} adresinde dinliyor...")
        
        while True:
            conn, addr = server.accept()
            
            if 'X' not in game.players:
                player_symbol = 'X'
            elif 'O' not in game.players:
                player_symbol = 'O'
            else:
                conn.send(json.dumps({"type": "FULL", "msg": "Sunucu dolu. Lütfen daha sonra deneyin."}).encode('utf-8'))
                conn.close()
                continue

            thread = threading.Thread(target=handle_client, args=(conn, addr, player_symbol))
            thread.start()
            
            print(f"[AKTİF BAĞLANTI SAYISI] {threading.active_count() - 1}")
            
    except socket.error as e:
        print(f"Soket Hatası: {e}")
    finally:
        server.close()

if __name__ == "__main__":
    start_server()