#!/usr/bin/env python3
import socket
import threading
import time
import paramiko
import traceback

HOST = '127.0.0.1'
PORT = 2222


class ServerHandler(paramiko.ServerInterface):
    """Обработчик серверных запросов"""

    def __init__(self):
        self.event = threading.Event()

    def check_auth_password(self, username, password):
        """Проверка парольной аутентификации"""
        print(f"      Сервер: проверка пароля для '{username}'")
        if username == "alice" and password == "bob123":
            print(f"      Сервер: ✓ аутентификация успешна")
            return paramiko.AUTH_SUCCESSFUL
        print(f"      Сервер: ✗ неверный пароль")
        return paramiko.AUTH_FAILED

    def get_allowed_auths(self, username):
        """Разрешенные методы аутентификации"""
        return "password"

    def check_channel_request(self, kind, chanid):
        """Проверка запроса канала"""
        if kind == "session":
            return paramiko.OPEN_SUCCEEDED
        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED


class SSHServer:
    """SSH Сервер"""

    def __init__(self):
        self.host_key = paramiko.RSAKey.generate(2048)

    def start(self):
        """Запуск сервера"""
        try:
            # Создание TCP сокета
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.sock.bind((HOST, PORT))
            self.sock.listen(1)

            print("\n" + "=" * 70)
            print("ЛАБОРАТОРНАЯ РАБОТА №1: SSH РУКОПОЖАТИЕ (СЕРВЕР)")
            print("=" * 70)
            print(f"[СЕРВЕР] Запущен на {HOST}:{PORT}")
            print("[СЕРВЕР] Ожидание подключения клиента...")

            # Принимаем клиента
            self.client_sock, self.addr = self.sock.accept()
            print(f"\n[СЕРВЕР] ✓ Клиент подключен: {self.addr[0]}:{self.addr[1]}")

            # Выполняем рукопожатие
            self.do_handshake()

        except Exception as e:
            print(f"[СЕРВЕР] Ошибка: {e}")
            traceback.print_exc()

    def do_handshake(self):
        """Выполнение полного SSH рукопожатия"""

        # ШАГ 1: TCP Handshake
        print("\n[ШАГ 1] TCP 3-WAY HANDSHAKE")
        print("   Клиент -> Сервер: SYN")
        print("   Сервер -> Клиент: SYN-ACK")
        print("   Клиент -> Сервер: ACK")
        print("   ✓ TCP соединение установлено")

        # ШАГ 2: Обмен версиями
        print("\n[ШАГ 2] ОБМЕН ВЕРСИЯМИ SSH")

        # Отправляем версию сервера
        server_version = "SSH-2.0-Server\r\n"
        self.client_sock.send(server_version.encode())
        print(f"   Сервер -> Клиент: SSH-2.0-Server")

        # Получаем версию клиента
        client_version = self.client_sock.recv(256).decode().strip()
        print(f"   Клиент -> Сервер: {client_version}")
        print("   ✓ Версии протокола согласованы")

        # ШАГ 3: Криптографическое рукопожатие
        print("\n[ШАГ 3] КРИПТОГРАФИЧЕСКОЕ РУКОПОЖАТИЕ")

        # Создаем SSH транспорт
        self.transport = paramiko.Transport(self.client_sock)
        self.transport.add_server_key(self.host_key)
        self.transport.local_version = "SSH-2.0-Server"

        # Создаем обработчик
        handler = ServerHandler()

        print("   Сервер -> Клиент: SSH_MSG_KEXINIT")
        print("   Клиент -> Сервер: SSH_MSG_KEXINIT")
        print("   Сервер -> Клиент: Открытый ключ сервера")
        print("   Клиент -> Сервер: Зашифрованный общий секрет")

        # Запускаем сервер
        self.transport.start_server(server=handler)

        print("   Сервер -> Клиент: SSH_MSG_NEWKEYS")
        print("   ✓ Криптографические параметры согласованы")

        # Сессионный ключ
        try:
            session_id = self.transport.get_session_id()
        except:
            session_id = self.transport.session_id
        print(f"\n   Сессионный ключ: {session_id.hex()[:16]}...")

        # ШАГ 4: Аутентификация
        print("\n[ШАГ 4] АУТЕНТИФИКАЦИЯ")
        print("   Ожидание аутентификации клиента...")

        # Ждем аутентификацию
        start_time = time.time()
        authenticated = False

        while time.time() - start_time < 30:
            if self.transport.is_authenticated():
                authenticated = True
                break
            time.sleep(0.5)

        if authenticated:
            print("   Клиент -> Сервер: SSH_MSG_USERAUTH_REQUEST")
            print("   Сервер -> Клиент: SSH_MSG_USERAUTH_SUCCESS")
            print("   ✓ Аутентификация успешна")

            print("\n" + "=" * 70)
            print("✓ SSH РУКОПОЖАТИЕ УСПЕШНО ЗАВЕРШЕНО")
            print("=" * 70)

            # Принимаем канал
            channel = self.transport.accept(5)
            if channel:
                data = channel.recv(1024)
                print(f"\n[СЕРВЕР] Получено: {data.decode().strip()}")
                channel.send("OK\n".encode())
                channel.close()
        else:
            print("   ✗ Аутентификация не выполнена")

        self.transport.close()
        self.client_sock.close()
        self.sock.close()


class SSHClient:
    """SSH Клиент"""

    def __init__(self):
        self.username = "alice"
        self.password = "bob123"

    def connect(self):
        """Подключение к серверу"""
        try:
            # Создание TCP сокета
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

            print("\n" + "=" * 70)
            print("ЛАБОРАТОРНАЯ РАБОТА №1: SSH РУКОПОЖАТИЕ (КЛИЕНТ)")
            print("=" * 70)
            print(f"[КЛИЕНТ] Подключение к {HOST}:{PORT}...")

            self.sock.connect((HOST, PORT))
            print(f"[КЛИЕНТ] ✓ Подключено к серверу")

            # Выполняем рукопожатие
            self.do_handshake()

        except Exception as e:
            print(f"[КЛИЕНТ] Ошибка: {e}")
            traceback.print_exc()

    def do_handshake(self):
        """Выполнение полного SSH рукопожатия"""

        # ШАГ 1: TCP Handshake
        print("\n[ШАГ 1] TCP 3-WAY HANDSHAKE")
        print("   Клиент -> Сервер: SYN")
        print("   Сервер -> Клиент: SYN-ACK")
        print("   Клиент -> Сервер: ACK")
        print("   ✓ TCP соединение установлено")

        # ШАГ 2: Обмен версиями
        print("\n[ШАГ 2] ОБМЕН ВЕРСИЯМИ SSH")

        # Получаем версию сервера
        server_version = self.sock.recv(256).decode().strip()
        print(f"   Сервер -> Клиент: {server_version}")

        # Отправляем версию клиента
        client_version = "SSH-2.0-Client\r\n"
        self.sock.send(client_version.encode())
        print(f"   Клиент -> Сервер: SSH-2.0-Client")
        print("   ✓ Версии протокола согласованы")

        # ШАГ 3: Криптографическое рукопожатие
        print("\n[ШАГ 3] КРИПТОГРАФИЧЕСКОЕ РУКОПОЖАТИЕ")

        # Создаем SSH транспорт
        self.transport = paramiko.Transport(self.sock)
        self.transport.local_version = "SSH-2.0-Client"

        print("   Сервер -> Клиент: SSH_MSG_KEXINIT")
        print("   Клиент -> Сервер: SSH_MSG_KEXINIT")
        print("   Сервер -> Клиент: Открытый ключ")
        print("   Клиент -> Сервер: Зашифрованный секрет")

        # Запускаем клиент
        self.transport.start_client()

        print("   Сервер -> Клиент: SSH_MSG_NEWKEYS")
        print("   ✓ Криптографические параметры согласованы")

        # Получаем ключ сервера
        server_key = self.transport.get_remote_server_key()
        print(f"\n   Ключ сервера: {server_key.get_name()}")

        # Сессионный ключ
        try:
            session_id = self.transport.get_session_id()
        except:
            session_id = self.transport.session_id
        print(f"   Сессионный ключ: {session_id.hex()[:16]}...")

        # ШАГ 4: Аутентификация
        print("\n[ШАГ 4] АУТЕНТИФИКАЦИЯ")
        print(f"   Попытка аутентификации пользователя '{self.username}'...")

        try:
            # Отправляем запрос аутентификации
            print("   Клиент -> Сервер: SSH_MSG_USERAUTH_REQUEST")
            self.transport.auth_password(self.username, self.password)
            print("   Сервер -> Клиент: SSH_MSG_USERAUTH_SUCCESS")
            print("   ✓ Аутентификация успешна")

            print("\n" + "=" * 70)
            print("✓ SSH РУКОПОЖАТИЕ УСПЕШНО ЗАВЕРШЕНО")
            print("=" * 70)

            # Отправляем тестовое сообщение
            channel = self.transport.open_session()
            channel.send("Привет от Алисы!\n".encode())
            response = channel.recv(1024).decode()
            print(f"\n[КЛИЕНТ] Ответ сервера: {response.strip()}")
            channel.close()

        except paramiko.AuthenticationException:
            print("   ✗ Ошибка аутентификации")
        except Exception as e:
            print(f"   ✗ Ошибка: {e}")

        self.transport.close()
        self.sock.close()


def main():
    """Главная функция"""
    print("=" * 70)
    print("ЛАБОРАТОРНАЯ РАБОТА №1")
    print("Реализация SSH рукопожатия")
    print("Вариант: SSH протокол")
    print("=" * 70)

    # Запускаем сервер в потоке
    server = SSHServer()
    server_thread = threading.Thread(target=server.start)
    server_thread.daemon = True
    server_thread.start()

    # Даем серверу время запуститься
    time.sleep(1)

    # Запускаем клиента
    client = SSHClient()
    client.connect()

    # Ждем завершения
    time.sleep(3)
    print("\nПрограмма завершена")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nПрограмма прервана пользователем")
    except Exception as e:
        print(f"\nОшибка: {e}")
        traceback.print_exc()