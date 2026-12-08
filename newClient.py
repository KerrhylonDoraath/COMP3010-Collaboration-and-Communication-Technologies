import socket
import threading
from tkinter import *
import time
import tkinter.messagebox

HOST = "127.0.0.1"
PORT = 64000

#Protocol descriptions
LOBBY_ACCEPT = "LOBBY_OK"
LOBBY_REQUEST = "LOBBY_REQUEST_OK"
LOBBY_REJECT = "LOBBY_REJECT"
TERMINATE = "TERMINATE"
CONN_ACCEPT = "CONN_OK"
CONFIG_FLAG = "CFG"
NEW_LOBBY = "NEW_LOBBY"
SERVER_END = "BYE"

NUMERIC = "0123456789"

def isNum(item: str) -> bool:
    for x in item:
        if x in NUMERIC:
            continue
        return False
    return True


class SocketConnClient:
    def __init__(self):
        self.connected = False
        self.outMessageBuffer = []

    def startConnection(self) -> bool:
        if self.connected:
            return True
        try:
            self.mainSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.mainSocket.connect((HOST, PORT))
            self.mainSocket.settimeout(5)
            resp = self.mainSocket.recv(1024).decode("utf-8")
            
            if resp == CONN_ACCEPT:
                self.connected = True
            else:
                raise TimeoutError
            
            self.mainSocket.settimeout(None)
            self.messageSender = threading.Thread(target=self.bufferIterator)
            self.messageSender.start()
            self.messageReceiver = threading.Thread(target=self.receiver)
            self.messageReceiver.start()
            
            return True
        except TimeoutError:
            return False

    def pushMessage(self, text):
        self.outMessageBuffer.append(text)

    def _sendMessage(self, text):
        try:
            self.mainSocket.send(bytes(text, encoding="utf-8"))
        except:
            pass

    def bufferIterator(self):
        while self.connected:
            while len(self.outMessageBuffer) > 0:
                self._sendMessage(self.outMessageBuffer.pop(0))
            time.sleep(0.1)

    def receiver(self):
        while self.connected:
            try:
                resp = self.mainSocket.recv(1024).decode("utf-8")
            except ConnectionResetError:
                break
            except ConnectionAbortedError:
                break
            if resp == "":
                print("The server has closed the connection.")
                self.endConnection()
                break

            elif resp == LOBBY_ACCEPT or resp == LOBBY_REQUEST:
                lobbyNum = self.mainSocket.recv(1024).decode("utf-8")
                CP.permitOnwards = True
                CP.destroyWindow()
            elif resp == LOBBY_REJECT:
                tkinter.messagebox.showerror("Error", "Invalid lobby.") 
            elif resp == "MSG":
                messageContent = self.mainSocket.recv(1024).decode("utf-8")
                print(messageContent)
            elif resp == SERVER_END:
                print("The server has closed the connection.")
                self.connected = False
                CP.attemptConnection()
                break
            else:
                print(f"Received: {resp}")

    def endConnection(self):
        self._sendMessage(bytes(TERMINATE, encoding="utf-8"))
        self.mainSocket.close()
        self.connected = False
        try:
            self.messageSender.join()
        except AttributeError:
            pass
        

class ChatWindow:
    def __init__(self):
        self.root = Tk()
        self.root.title("Client Text")
        self.root.geometry("200x150")
        self.root.config(bg="#363A41")

        Label(self.root, text="Send a message to the server")\
                         .pack(anchor="n", padx=10, pady=(10, 0))

        self.textEntry = Entry(self.root, width=16)
        self.textEntry.pack(anchor="n", padx=10, pady=10)
        self.textEntry.bind("<Return>", lambda e: self.sendMessage())
        self.textEntry.focus_set()

    def sendMessage(self):
        text = self.textEntry.get()
        SCC.pushMessage("MSG")
        time.sleep(0.1)
        SCC.pushMessage(text)
        self.textEntry.delete(0, END)
        self.textEntry.focus_set()

    def loop(self):
        self.root.mainloop()

class ConnectorPanel:
    def __init__(self):
        self.alive = True
        self.permitOnwards = False
        self.root = Tk()
        self.root.title("Client Lobby Connector")
        self.root.geometry("300x200")
        self.root.config(bg="#353A41")


        self.IdentityFrame = Frame(self.root, bg="#707070")
        self.IdentityFrame.pack(anchor="n", padx=10, pady=10)

        Label(self.IdentityFrame, text="Enter a username: ")\
                                  .pack(side=LEFT, padx=5)

        self.identityEntry = Entry(self.IdentityFrame, width=16)
        self.identityEntry.pack(side=RIGHT, padx=5, pady=10)
        

        self.LobbyFrame = Frame(self.root, bg="#707070")
        self.LobbyFrame.pack(anchor="n", padx=0, pady=(10, 0))

        self.LobbyEntryFrame = Frame(self.LobbyFrame, bg="#707070")
        self.LobbyEntryFrame.pack(side=RIGHT)

        Label(self.LobbyEntryFrame, text="Enter the lobby number")\
                         .pack(anchor="n", padx=10, pady=10)

        self.lobbyNum = Entry(self.LobbyEntryFrame, width=10)
        self.lobbyNum.pack(anchor="n", padx=10, pady=10)
        self.lobbyNum.bind("<Return>", lambda e: self.verifyLobby())
        self.lobbyNum.focus_set()

        self.newLobbyButton = Button(self.LobbyFrame, text="Create new Lobby", command=self.newLobby)
        self.newLobbyButton.pack(side=LEFT, padx=5, pady=5)

        self.reconnectButton = Button(self.root, text="Reconnect", state="disabled", command=self.attThread)
        self.reconnectButton.pack(anchor="n", padx=10, pady=10)

        self.attThread()

    def grantPermit(self):
        self.permitOnwards = True

    def attThread(self):
        connectorThread = threading.Thread(target=self.attemptConnection)
        connectorThread.start()

    def attemptConnection(self) -> bool:
        if self.alive:
            self.reconnectButton.config(state="disabled")
            if SCC.startConnection():
                return
            self.reconnectButton.config(state="normal")
            tkinter.messagebox.showerror("Error", "Could not contact server. Please ensure the server is on and the address is reachable and try again.")
            return

    def newLobby(self):
        if SCC.connected:
            username = self.identityEntry.get()
            if username == "":
                tkinter.messagebox.showerror("Error", "Please enter a username.")
                return
            SCC.pushMessage(NEW_LOBBY)
            SCC.pushMessage(username)

    def verifyLobby(self):
        testLobby = self.lobbyNum.get()
        time.sleep(0.1)
        username = self.identityEntry.get()
        if username == "":
            tkinter.messagebox.showerror("Error", "Please enter a username.")
            return
        self.lobbyNum.delete(0, END)
        if isNum(testLobby):
            if SCC.connected:
                SCC.pushMessage(CONFIG_FLAG)
                time.sleep(0.1)
                SCC.pushMessage(testLobby)
                time.sleep(0.1)
                SCC.pushMessage(username)
        else:      
            tkinter.messagebox.showerror("Error", "Please enter a valid lobby number.")

    def destroyWindow(self):
        if self.alive:
            self.alive = False
            self.root.destroy()
            
    def loop(self):
        self.root.mainloop()

SCC = SocketConnClient()

CP = ConnectorPanel()
CP.loop()
if CP.permitOnwards:
    CW = ChatWindow()
    CW.loop()
SCC.endConnection()
