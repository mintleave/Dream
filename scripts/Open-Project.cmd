@echo off
setlocal
title Open DreamBeach with UE 5.4
set "UE=D:\Epic Games\UE_5.4\Engine\Binaries\Win64\UnrealEditor.exe"
set "PROJ=%~dp0..\DreamBeach\DreamBeach.uproject"

if not exist "%UE%" (
    echo [ERROR] Unreal Editor 5.4 not found:
    echo         %UE%
    echo         Please check the engine install path.
    pause
    exit /b 1
)
if not exist "%PROJ%" (
    echo [ERROR] Project file not found:
    echo         %PROJ%
    pause
    exit /b 1
)

echo Opening DreamBeach with UE 5.4 ...
start "" "%UE%" "%PROJ%"
exit /b 0
