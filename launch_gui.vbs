Option Explicit
Dim shell, fs, folder, script, cmd
Set shell = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
folder = fs.GetParentFolderName(WScript.ScriptFullName)
script = Chr(34) & folder & "\app.py" & Chr(34)
shell.CurrentDirectory = folder
On Error Resume Next
Err.Clear
cmd = "pyw -3 " & script
shell.Run cmd, 0, False
If Err.Number <> 0 Then
    Err.Clear
    shell.Run "pythonw " & script, 0, False
End If
If Err.Number <> 0 Then
    MsgBox "Cannot start Python GUI. Install Python 3.12 and check pyw/pythonw.", 16, "Aera Sync Next"
End If
On Error GoTo 0
