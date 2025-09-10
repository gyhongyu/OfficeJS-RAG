@echo off
title ChromaDB Server (OfficeJS-RAG)

echo Starting ChromaDB Server for OfficeJS-RAG...
echo.
echo   Database Path: .\office_js_kb
echo   Port: 8013
echo.
echo This window must remain open to keep the database running.
echo Press Ctrl+C to stop the server.
echo.

rem Assuming 'chroma' is in the system's PATH.
rem If not, you may need to provide the full path to chroma.exe.
"C:\Users\eric peng\AppData\Roaming\Python\Python312\Scripts\chroma.exe" run --path  ./office_js_kb --port 8013
