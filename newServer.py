##Server prototype

import random
import socket
import threading
import time
from tkinter import *

HOST = "127.0.0.1"
PORT = 64000

MAX_BACKLOG = 100

class ChatRooms:
    lobbies = []

    @staticmethod
    def getRoomNumber():
        while True:
            chatRoom = random.randint(10000, 50000)
            if chatRoom not in ChatRooms.lobbies:
                ChatRooms.lobbies.append(chatRoom)
                return chatRoom

    def __init__(self):
        self.lobbyNumber = ChatRooms.getRoomNumber()


class MessageManager:

    lobbyGroups = []
    
    def __init__(self, conn, addr):
        self.lobby = None
        self.username = None
        self.conn = conn
        self.addr = addr
        self.outMessageBuffer = []
        self.live = True

        self.messageSender = threading.Thread(target=self.bufferIterator)
        self.messageSender.start()

        self.messageReceiver = threading.Thread(target=self.receiver)
        self.messageReceiver.start()
        

    def setLobby(self, lobbyNumber):
        self.lobby = lobbyNumber

    def getLobby(self):
        return self.lobby

    def _sendMessage(self, text):
        try:
            self.conn.send(bytes(text, encoding="utf-8"))
            if text == "BYE":
                self.live = False
        except:
            pass

    def pushMessage(self, text):
        self.outMessageBuffer.append(text)

    def bufferIterator(self):
        while self.live:
            while len(self.outMessageBuffer) > 0:
                self._sendMessage(self.outMessageBuffer.pop(0))
            time.sleep(0.1)

    def receiver(self):
        while self.live:
            try:
                resp = self.conn.recv(1024).decode("utf-8")
            except ConnectionResetError:
                break
            except ConnectionAbortedError:
                break
            if resp == "TERMINATE" or resp == "":
                break
            elif resp == "CFG":
                lobbyNum = self.conn.recv(1024).decode("utf-8")
                usernameProspect = self.conn.recv(1024).decode("utf-8")
                
                added = False
                for lobby in MessageManager.lobbyGroups:
                    if lobby[0] == lobbyNum:
                        lobby[1].append(self)
                        added = True
                        break
                if added:
                    self.pushMessage("LOBBY_OK")
                    self.pushMessage(str(lobbyNum))
                    self.setLobby(str(lobbyNum))
                    self.username = usernameProspect
                else:
                    self.pushMessage("LOBBY_REJECT")
                
            elif resp == "MSG":
                outMessage = self.conn.recv(1024).decode("utf-8")
                print(f"MESSAGE from {self.addr}: {outMessage}")
                for lobby in MessageManager.lobbyGroups:
                    if lobby[0] == self.getLobby():
                        for member in lobby[1]:
                            member.pushMessage("MSG")
                            member.pushMessage(self.username + ": " + outMessage)

            elif resp == "NEW_LOBBY":
                usernameProspect = self.conn.recv(1024).decode("utf-8")
                newLobby = ChatRooms.getRoomNumber()
                self.pushMessage("LOBBY_REQUEST_OK")
                self.pushMessage(str(newLobby))
                self.setLobby(str(newLobby))
                self.username = usernameProspect
                MessageManager.lobbyGroups.append((str(newLobby), [self]))
                print(MessageManager.lobbyGroups)
            else:
                print(resp)
        self.conn.close()
        print(f"Closed connection from {self.addr}")

    @staticmethod
    def killThreads():
        for member in MessageManager.lobbyGroups:
            for connection in member[1]:
                connection.live = False
                connection.pushMessage("BYE")
                print("Killing messenger")
                connection.messageSender.join()
                print("Killed messenger")
                connection.messageReceiver.join()
                print("Killed receiver")

    def personalKill(self):
        self.pushMessage("BYE")
        print("Killing messenger")
        self.messageSender.join()
        print("Killed messenger")
        self.conn.close()
        self.messageReceiver.join()
        print("Killed receiver")
            

class SocketConnector:

    activeConnections = []
    
    def __init__(self):
        self.masterSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.masterSocket.bind((HOST, PORT))
        self.masterSocket.listen(MAX_BACKLOG)
        self.live = True

    def killSocket(self):
        self.live = False
        terminatorSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        terminatorSocket.connect((HOST, PORT))
        terminatorSocket.send(bytes("TERMINATE", encoding="utf-8"))
        terminatorSocket.close()
        MessageManager.killThreads()
        
        for conn in SocketConnector.activeConnections:
            conn.personalKill()

    def connectionAcceptor(self):
        while self.live:
            connection, address = self.masterSocket.accept()
            print(f"Established connection from {address}")
            connection.send(bytes("CONN_OK", encoding="utf-8"))
            if self.live:
                SocketConnector.activeConnections.append(MessageManager(connection, address))


class ControlInterface:
    def __init__(self):
        self.terminatedSocket = False

        self.SC = SocketConnector()
        
        self.root = Tk()
        self.root.title("Server Control")
        self.root.geometry("200x100")

        self.haltButton = Button(self.root, text="Stop Server", command=self.terminateSocket)
        self.haltButton.pack()

        self.testThread = threading.Thread(target=self.SC.connectionAcceptor)
        self.testThread.start()

    def terminateSocket(self):
        self.terminatedSocket = True
        self.SC.killSocket()
        self.root.destroy()

    def loop(self):
        self.root.mainloop()
        if not self.terminatedSocket:
            self.SC.killSocket()
        self.testThread.join()
        print("Terminated socket generator")

CI = ControlInterface()
CI.loop()
