#Requires AutoHotkey v2.0
#SingleInstance Force

CoordMode "Mouse", "Screen"
SetTitleMatchMode 2

JoinArgs(startIndex) {
  out := ""
  Loop A_Args.Length - startIndex + 1 {
    idx := startIndex + A_Index - 1
    if (A_Index > 1) {
      out .= " "
    }
    out .= A_Args[idx]
  }
  return out
}

if (A_Args.Length < 1) {
  ExitApp 1
}

cmd := StrLower(A_Args[1])

switch cmd {
  case "click":
    if (A_Args.Length < 3)
      ExitApp 2
    x := A_Args[2] + 0
    y := A_Args[3] + 0
    btn := (A_Args.Length >= 4) ? A_Args[4] : "Left"
    count := (A_Args.Length >= 5) ? A_Args[5] + 0 : 1
    Click x, y, count, btn

  case "move":
    if (A_Args.Length < 3)
      ExitApp 2
    x := A_Args[2] + 0
    y := A_Args[3] + 0
    MouseMove x, y, 0

  case "type":
    text := JoinArgs(2)
    SendText text

  case "keys":
    keys := JoinArgs(2)
    Send keys

  case "start":
    Send "{LWin}"

  case "search":
    text := JoinArgs(2)
    Send "{LWin}"
    Sleep 100
    SendText text
    Sleep 100
    Send "{Enter}"

  case "run":
    target := JoinArgs(2)
    Run target

  case "activate":
    title := JoinArgs(2)
    if (!WinExist(title)) {
      ExitApp 4
    }
    WinActivate title

  case "sleep":
    ms := (A_Args.Length >= 2) ? A_Args[2] + 0 : 250
    Sleep ms

  default:
    ExitApp 3
}

ExitApp 0
