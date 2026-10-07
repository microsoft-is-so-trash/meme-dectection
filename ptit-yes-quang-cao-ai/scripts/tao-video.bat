@echo off
chcp 65001 >nul
REM Kéo thả thư mục thi (chứa video.json, anh\, giong\) vào file này để dựng video.
set "THI=%~1"
if "%THI%"=="" set "THI=%USERPROFILE%\Desktop\thi"
python "%~dp0make_video.py" "%THI%"
if errorlevel 1 (echo. & echo Có lỗi, đọc dòng [LỖI] ở trên.) else (start "" "%THI%\out\quang-cao.mp4")
pause
