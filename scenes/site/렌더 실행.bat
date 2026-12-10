@echo off
setlocal EnableDelayedExpansion
chcp 65001 > nul
cd /d "%~dp0"
echo [%date% %time%] 시작 > 실행기록.txt
set "BLENDER="
rem 1) 흔한 설치 위치들
for %%R in ("%ProgramFiles%\Blender Foundation" "%ProgramFiles%\Steam\steamapps\common" "%ProgramFiles(x86)%\Steam\steamapps\common" "%LOCALAPPDATA%\Programs" "%LOCALAPPDATA%\Microsoft\WindowsApps" "D:\Program Files\Blender Foundation" "D:\SteamLibrary\steamapps\common" "E:\SteamLibrary\steamapps\common") do (
  if exist "%%~R" for /f "delims=" %%F in ('dir /b /s "%%~R\blender.exe" 2^>nul') do if not defined BLENDER set "BLENDER=%%F"
)
rem 1-2) 시작 메뉴 바로가기
if not defined BLENDER for %%R in ("%APPDATA%\Microsoft\Windows\Start Menu\Programs" "%ProgramData%\Microsoft\Windows\Start Menu\Programs") do (
  if exist "%%~R" for /f "delims=" %%F in ('dir /b /s "%%~R\Blender*.lnk" 2^>nul') do if not defined BLENDER set "BLENDER=%%F"
)
rem 2) PATH 에 등록된 blender
if not defined BLENDER for /f "delims=" %%F in ('where blender 2^>nul') do if not defined BLENDER set "BLENDER=%%F"
rem 3) 직접 지정
if not defined BLENDER (
  echo blender.exe 를 찾지 못했어요.
  echo blender.exe 파일을 이 창에 끌어다 놓고 Enter 를 누르세요.
  set /p "BLENDER="
)
set "BLENDER=!BLENDER:"=!"
if /i "!BLENDER:~-4!"==".lnk" (
  for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "(New-Object -ComObject WScript.Shell).CreateShortcut($env:BLENDER).TargetPath"`) do set "BLENDER=%%T"
)
if /i "!BLENDER:~-20!"=="blender-launcher.exe" set "BLENDER=!BLENDER:blender-launcher.exe=blender.exe!"
echo 찾은 Blender: [!BLENDER!] >> 실행기록.txt
if not exist "!BLENDER!" (
  echo 이 경로에 blender.exe 가 없어요: !BLENDER!
  echo 경로 없음 >> 실행기록.txt
  pause
  exit /b 1
)
echo 사용하는 Blender: !BLENDER!
if not exist out mkdir out
echo 렌더 시작 >> 실행기록.txt
echo 렌더 중이에요. 몇 분 걸릴 수 있어요...
"!BLENDER!" -b -P style_room.py -- out corner_work-photo corner_photo-tool corner_tool-entry corner_entry-work dollhouse_NE > out\log.txt 2>&1
echo 렌더 종료 (코드 !errorlevel!) >> 실행기록.txt
findstr /c:"render device" /c:"GPU:" /c:"Error:" /c:"Traceback" out\log.txt | findstr /v /c:"strokes set empty"
echo.
echo 끝났어요. out 폴더에 .exr 파일 13개가 생겼는지 확인하고 Claude 에게 "렌더 끝" 이라고 말해 주세요.
pause
