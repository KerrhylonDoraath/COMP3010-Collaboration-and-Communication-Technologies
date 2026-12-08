# COMP3010-Collaboration-and-Communication-Technologies
The coursework for the module COMP3010. This is the python server lo-fi prototype.

## Basic Operation

The scripts are designed to run on two separately-running interpreters. One can run the server, and `n` number of additional interpreters can run clients. If this is to run across multiple computers, you would need to change the host IP address on line `9` of the server script, and `7` of the client script.

The server does not need to be running before the clients, but it MUST run at some time during the client's lifespan else the system will not work.
As this is a prototype, the project has not been designed with future maintenance in mind, it is purely to demonstrate a <i>proof-of-concept</i>. 
There may be a few bugs in the system. None of the threads are daemonic, so killing them is unlikely to cause any major issues if they are left hanging. However, please be cautious if using this for extended time, it is just a prototype!

Lastly, the port can be changed, I set it to that because I like the number 64 and 64000 is a public port.
