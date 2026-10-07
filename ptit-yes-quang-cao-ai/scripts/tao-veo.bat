@echo off
chcp 65001 >nul
REM Kéo thả thư mục thi (có veo.json, video.json, anh\) vào file này:
REM tự tạo clip Veo 3.1 (gốc + extend) qua API rồi tự dựng video. Tốn phí API Veo, xem VEO-3.1.md.
set "THI=%~1"
if "%THI%"=="" set "THI=%USERPROFILE%\Desktop\thi"
python "%~dp0veo_extend.py" "%THI%" --dung-video
if errorlevel 1 (echo. & echo Có lỗi, đọc dòng [LỖI] ở trên.) else (start "" "%THI%\out\quang-cao.mp4")
pause
