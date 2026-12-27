@echo off
cd /d "%~dp0"
if exist data\cellular type nul > data\cellular\stop.flag
