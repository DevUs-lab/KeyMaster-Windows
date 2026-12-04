@echo off
setlocal
rem Legacy launcher name retained for existing shortcuts.
rem KeyMaster replaces KTouch Replica; this file starts the new application.
set "ROOT=%~dp0"
call "%ROOT%Launch KeyMaster.bat"
