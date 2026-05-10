@echo off
chcp 65001 > nul
echo ========================================
echo   총알 피하기 게임 빌드 스크립트
echo ========================================
echo.
echo [1/3] PyInstaller 설치 중...
pip install pyinstaller
echo.
echo [2/3] 의존 패키지 설치 중...
if exist requirements.txt pip install -r requirements.txt
echo.
echo [3/3] 실행 파일 빌드 중...
pyinstaller --onefile --windowed main.py
echo.
echo ========================================
echo   빌드 완료! dist/main.exe 를 확인하세요.
echo ========================================
pause
