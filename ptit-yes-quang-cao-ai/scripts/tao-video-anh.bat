@echo off
chcp 65001 >nul
REM Bản nháp an toàn: dựng video TỪ ẢNH, bỏ qua clip Flow (khóa "background" trong video.json).
set "THI=%~1"
if "%THI%"=="" set "THI=%USERPROFILE%\Desktop\thi"
python "%~dp0make_video.py" "%THI%" --anh
if errorlevel 1 (echo. & echo Có lỗi, đọc dòng [LỖI] ở trên.) else (start "" "%THI%\out\quang-cao.mp4")
pause
