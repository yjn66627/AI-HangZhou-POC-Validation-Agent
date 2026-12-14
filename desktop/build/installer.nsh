Unicode true
RequestExecutionLevel user

!define APP_NAME "AI POC验证与技术决策智能体"
!define APP_EXE "AI-POC-Desktop-App.exe"
!define APP_VERSION "2.0.0"
!define APP_PUBLISHER "AI杭州超级智能体赛·群贤智研同盟(独立桌面改造版)"
!define UNINSTALL_REG_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\AIPOCValidationDesktop"
!define USER_DATA_DIR "$APPDATA\AIPOCValidationDesktop"

Name "${APP_NAME} V${APP_VERSION}"
OutFile "release\AI-POC-Desktop-App-${APP_VERSION}-Windows-x64-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\AI-POC-Desktop-App"
InstallDirRegKey HKCU "${UNINSTALL_REG_KEY}" "InstallLocation"
SetCompressor /SOLID lzma
SetCompressorDictSize 32

!include "MUI2.nsh"
!define MUI_ICON "assets/icon.ico"
!define MUI_UNICON "assets/icon.ico"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "欢迎安装 ${APP_NAME} V${APP_VERSION}"
!define MUI_WELCOMEPAGE_TEXT "本安装包自带独立 Windows x64 运行环境（Electron 桌面容器 + 内置 Python 3.12 / FastAPI + SQLite 本地引擎），无需额外安装 Python 或 Node.js，启动时不弹出后台终端窗口。$\r$\n$\r$\n所有实验项目、数据库、密钥保险箱与报告均独立保存在用户目录 (%APPDATA%\AIPOCValidationDesktop)，升级与常规卸载均默认保留您的数据。"
!define MUI_DIRECTORYPAGE_TEXT_TOP "请选择程序安装目录（默认安装在当前用户的 LocalAppData\Programs\AI-POC-Desktop-App，不修改系统全局环境）："
!define MUI_FINISHPAGE_RUN "$INSTDIR\${APP_EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "立即启动 ${APP_NAME}"
!define MUI_FINISHPAGE_RUN_NOTCHECKED

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "SimpChinese"

Section "主程序安装" SecMain
  SectionIn RO

  ; Ensure any running instance of the desktop app is closed cleanly before writing files
  nsExec::ExecToLog 'taskkill.exe /F /IM "${APP_EXE}" /T'

  SetOutPath "$INSTDIR"
  File /r "release\win-unpacked\*.*"

  WriteUninstaller "$INSTDIR\Uninstall.exe"

  ; Start Menu & Desktop Shortcuts
  CreateDirectory "$SMPROGRAMS\${APP_NAME}"
  CreateShortCut "$SMPROGRAMS\${APP_NAME}\${APP_NAME}.lnk" "$INSTDIR\${APP_EXE}" "" "$INSTDIR\${APP_EXE}" 0
  CreateShortCut "$SMPROGRAMS\${APP_NAME}\卸载 ${APP_NAME}.lnk" "$INSTDIR\Uninstall.exe" "" "$INSTDIR\Uninstall.exe" 0
  CreateShortCut "$DESKTOP\${APP_NAME}.lnk" "$INSTDIR\${APP_EXE}" "" "$INSTDIR\${APP_EXE}" 0

  ; Register in Windows Installed Apps (per-user HKCU)
  WriteRegStr HKCU "${UNINSTALL_REG_KEY}" "DisplayName" "${APP_NAME}"
  WriteRegStr HKCU "${UNINSTALL_REG_KEY}" "DisplayVersion" "${APP_VERSION}"
  WriteRegStr HKCU "${UNINSTALL_REG_KEY}" "Publisher" "${APP_PUBLISHER}"
  WriteRegStr HKCU "${UNINSTALL_REG_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL_REG_KEY}" "DisplayIcon" "$INSTDIR\${APP_EXE},0"
  WriteRegStr HKCU "${UNINSTALL_REG_KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${UNINSTALL_REG_KEY}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKCU "${UNINSTALL_REG_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINSTALL_REG_KEY}" "NoRepair" 1

  DetailPrint "安装完成。用户实验数据存储位置：${USER_DATA_DIR}"
SectionEnd

Section "Uninstall"
  ; Terminate running app and its child tree before removing binaries
  nsExec::ExecToLog 'taskkill.exe /F /IM "${APP_EXE}" /T'

  Delete "$DESKTOP\${APP_NAME}.lnk"
  Delete "$SMPROGRAMS\${APP_NAME}\${APP_NAME}.lnk"
  Delete "$SMPROGRAMS\${APP_NAME}\卸载 ${APP_NAME}.lnk"
  RMDir "$SMPROGRAMS\${APP_NAME}"

  ; Remove installed program files only (NEVER touches %APPDATA%\AIPOCValidationDesktop by default)
  RMDir /r "$INSTDIR\locales"
  RMDir /r "$INSTDIR\resources"
  Delete "$INSTDIR\*.*"
  RMDir /r "$INSTDIR"

  DeleteRegKey HKCU "${UNINSTALL_REG_KEY}"

  ; Silent uninstall ALWAYS preserves user data; interactive uninstall defaults to NO (preserve data)
  IfSilent preserve_data
  MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 "程序文件已卸载。是否同时彻底清除您的本地实验项目、SQLite 数据库、导出报告与密钥保险箱 (${USER_DATA_DIR})？$\r$\n$\r$\n点击【否(N)】（推荐默认）将安全保留全部本地实验资料，重装后可直接恢复。" IDNO preserve_data
  MessageBox MB_YESNO|MB_ICONEXCLAMATION|MB_DEFBUTTON2 "二次确认：彻底删除 ${USER_DATA_DIR} 不可撤销！确定要清除全部本地实验记录与模型配置吗？" IDNO preserve_data
  RMDir /r "${USER_DATA_DIR}"
  DetailPrint "已按用户二次确认清除本地用户数据目录。"
  Goto uninst_done

  preserve_data:
  DetailPrint "已保留本地用户数据目录：${USER_DATA_DIR}"
  IfSilent uninst_done
  MessageBox MB_OK|MB_ICONINFORMATION "卸载已完成。您的本地项目、SQLite 实验记录与报告已安全保留在：$\r$\n${USER_DATA_DIR}"

  uninst_done:
SectionEnd

