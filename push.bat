@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Push to GitHub
cd /d "%~dp0"

where git >nul 2>nul
if errorlevel 1 (
  echo Git is not installed. Get it from https://git-scm.com/download/win and run this again.
  goto fail
)
if exist ".git\" goto update

rem ---------- First run: connect this folder to your GitHub profile ----------
echo First-time setup. You only do this once.
echo.
set "GHUSER="
set /p "GHUSER=Your GitHub username: "
if not defined GHUSER goto baduser
set GHUSER | findstr /r /i /x "GHUSER=[a-z0-9][a-z0-9-]*" >nul
if errorlevel 1 goto baduser
set "REPO=https://github.com/%GHUSER%/%GHUSER%.git"

echo.
echo Looking for %REPO%
echo If a browser window opens, sign in to GitHub there.
git ls-remote "%REPO%" >nul
if errorlevel 1 (
  echo.
  echo Could not open that repository. Check that:
  echo   - you created a PUBLIC repository named exactly "%GHUSER%"
  echo   - you signed in to the right GitHub account
  goto fail
)

rem Use the repository's own default branch if it already has one.
set "BRANCH=main"
for /f "tokens=2" %%b in ('git ls-remote --symref "%REPO%" HEAD ^| findstr /b "ref:"') do set "BRANCH=%%b"
set "BRANCH=%BRANCH:refs/heads/=%"

powershell -NoProfile -Command "$p=Join-Path (Get-Location).ProviderPath 'README.md'; $t=[IO.File]::ReadAllText($p).Replace('YOUR_USERNAME',$env:GHUSER); [IO.File]::WriteAllText($p,$t)" <nul
if errorlevel 1 goto fail

git init -q -b "%BRANCH%"
if errorlevel 1 goto fail
git remote add origin "%REPO%"
git fetch -q --prune origin
if errorlevel 1 goto undo

rem If the repository already has commits, build on top of them and keep its other files.
git rev-parse -q --verify "origin/%BRANCH%" >nul 2>nul
if errorlevel 1 goto update
git reset -q "origin/%BRANCH%"
if errorlevel 1 goto undo
git ls-files -z --deleted | git checkout-index -z --stdin

:update
rem ---------- Every run: save, sync, push ----------
echo.
git add -A
git diff --cached --quiet
if not errorlevel 1 goto sync
git status --short
echo.
set "MSG="
set /p "MSG=What changed? (press Enter for 'Update profile'): "
if not defined MSG set "MSG=Update profile"
set "MSG=%MSG:"='%"
git commit -q -m "%MSG%"
if errorlevel 1 goto fail

:sync
for /f %%b in ('git branch --show-current') do set "BRANCH=%%b"
git fetch -q --prune origin
if errorlevel 1 goto fail
git rev-parse -q --verify "origin/%BRANCH%" >nul 2>nul
if errorlevel 1 goto push
git rebase -q "origin/%BRANCH%"
if errorlevel 1 (
  git rebase --abort
  echo.
  echo The same lines were also changed on github.com, so nothing was pushed.
  echo Your changes are safe on this PC.
  goto fail
)

:push
git push -u origin "%BRANCH%"
if errorlevel 1 goto fail
echo.
echo Done. Your profile is up to date.
echo.
pause
exit /b 0

:baduser
echo That does not look like a GitHub username.
goto fail

:undo
rem Forget the half-finished setup so the next run starts clean.
rmdir /s /q ".git"

:fail
echo.
echo Nothing was pushed. Read the message above, fix it, and run this again.
echo.
pause
exit /b 1
