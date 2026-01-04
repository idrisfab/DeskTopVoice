@echo off
cd /d "c:\OnyxDev\DeskTopVoice"
call venv\Scripts\activate.bat
edge-tts --list-voices > voices_list.txt 2>&1
type voices_list.txt
pause
