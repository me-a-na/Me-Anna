Option Explicit

Function QuoteArg(value)
  If Len(value) = 0 Then
    QuoteArg = """"""
    Exit Function
  End If

  If InStr(value, """") > 0 Then
    value = Replace(value, """", """""")
  End If

  If InStr(value, " ") > 0 Or InStr(value, vbTab) > 0 Then
    QuoteArg = """" & value & """"
  Else
    QuoteArg = value
  End If
End Function

Dim shell, cmd, i

If WScript.Arguments.Count < 1 Then
  WScript.Quit 1
End If

cmd = "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File " & QuoteArg(WScript.Arguments(0))
For i = 1 To WScript.Arguments.Count - 1
  cmd = cmd & " " & QuoteArg(WScript.Arguments(i))
Next

Set shell = CreateObject("WScript.Shell")
shell.Run cmd, 0, False
