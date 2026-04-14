; ══════════════════════════════════════════════════════
; N.E.O.N — Windows Installer Script (NSIS)
; Creates NeonSetup.exe with shortcuts and autostart
;
; Requirements: NSIS (https://nsis.sourceforge.io/)
; Build: right-click this file → "Compile NSIS Script"
; ══════════════════════════════════════════════════════

!include "MUI2.nsh"

Name "N.E.O.N — AI Assistant"
OutFile "NeonSetup_v2.exe"
InstallDir "$LOCALAPPDATA\Neon AI"
InstallDirRegKey HKCU "Software\NeonAI" "InstallDir"
RequestExecutionLevel admin

; Modern UI settings
!define MUI_ABORTWARNING
!define MUI_ICON "neon.ico"
!define MUI_UNICON "neon.ico"

; Pages
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES

; --- Finish Page with Ollama Reminder ---
!define MUI_FINISHPAGE_TITLE "Installation Complete: Your Buddy is Ready!"
!define MUI_FINISHPAGE_TEXT "N.E.O.N. has been installed successfully.$\r$\n$\r$\nIMPORTANT: N.E.O.N. requires Ollama to be installed on your system to function as the 'Brain'. If you don't have it, please download it from ollama.com after finishing this setup."
!define MUI_FINISHPAGE_RUN "$INSTDIR\NeonAI.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Launch N.E.O.N. now"
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

; ─── Install Section ──────────────────────────────────
Section "Install"
    SetOutPath "$INSTDIR"

    ; Kill any running instance so files can be overwritten
    ExecWait '"$SYSDIR\taskkill.exe" /F /IM NeonAI.exe /T'
    Sleep 2000
    Sleep 2000

    ; Copy main exe
    File "dist\NeonAI.exe"

    ; Copy config
    File "config.yaml"

    ; Create data directory
    CreateDirectory "$INSTDIR\data"

    ; Store install dir in registry
    WriteRegStr HKCU "Software\NeonAI" "InstallDir" "$INSTDIR"

    ; Desktop shortcut
    CreateShortcut "$DESKTOP\Neon AI.lnk" "$INSTDIR\NeonAI.exe" "" "$INSTDIR\NeonAI.exe" 0

    ; Start menu folder
    CreateDirectory "$SMPROGRAMS\Neon AI"
    CreateShortcut "$SMPROGRAMS\Neon AI\Neon AI.lnk" "$INSTDIR\NeonAI.exe"
    CreateShortcut "$SMPROGRAMS\Neon AI\Uninstall Neon.lnk" "$INSTDIR\Uninstall.exe"

    ; Auto-start with Windows
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Run" \
                "NeonAI" '"$INSTDIR\NeonAI.exe"'

    ; Copy README for friends
    File "README_FOR_FRIENDS.txt"

    ; Uninstaller
    WriteUninstaller "$INSTDIR\Uninstall.exe"

    ; Add/Remove Programs entry
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NeonAI" \
                "DisplayName" "N.E.O.N — AI Assistant"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NeonAI" \
                "UninstallString" '"$INSTDIR\Uninstall.exe"'
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NeonAI" \
                "Publisher" "Neon AI"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NeonAI" \
                "DisplayVersion" "1.0.0"
SectionEnd

; ─── Uninstall Section ────────────────────────────────
Section "Uninstall"
    ; Kill any running instance before removing files
    ExecWait '"$SYSDIR\taskkill.exe" /F /IM NeonAI.exe /T'
    Sleep 2000
    Sleep 2000

    ; Remove files
    Delete "$INSTDIR\NeonAI.exe"
    Delete "$INSTDIR\config.yaml"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir /r "$INSTDIR\data"
    RMDir "$INSTDIR"

    ; Remove shortcuts
    Delete "$DESKTOP\Neon AI.lnk"
    Delete "$SMPROGRAMS\Neon AI\Neon AI.lnk"
    Delete "$SMPROGRAMS\Neon AI\Uninstall Neon.lnk"
    RMDir "$SMPROGRAMS\Neon AI"

    ; Remove registry entries
    DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "NeonAI"
    DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NeonAI"
    DeleteRegKey HKCU "Software\NeonAI"
SectionEnd
