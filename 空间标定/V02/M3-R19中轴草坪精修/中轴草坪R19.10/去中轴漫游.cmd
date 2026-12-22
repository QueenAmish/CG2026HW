@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0"
set "APP=%ProgramFiles%\Blender Foundation\Blender 5.2\blender.exe"
if not exist "%APP%" (
  where blender.exe >nul 2>nul
  if errorlevel 1 (
    echo 未找到 Blender 5.2 。请手动打开 blend 文件，再从文本编辑器运行校园与入楼巡览.py。
    pause
    popd
    exit /b 1
  )
  set "APP=blender.exe"
)
"%APP%" --disable-autoexec "南校园_中轴草坪R19.10.blend" --python "校园与入楼巡览.py" --python "全区取景.py"
popd
