# HDMI audio fails: "could not establish a timeline"

Read this first if HDMI audio from this Mac stops working. It records one past incident, what was ruled out, and the fix that worked.

## Setup
- MacBook Pro M1 Max (`MacBookPro18,2`), macOS Tahoe 26.6.2 (25G83)
- Output over the built-in HDMI port to an LG ULTRAWIDE monitor (2560x1080), default output device, 2ch / 48 kHz
- HAL plug-ins installed: `MSTeamsAudioDevice.driver`, `ParrotAudioPlugin.driver` (Apple, shipped with the OS)
- Monitors and TVs connected have not changed over the months before the incident

## Symptom signature
- `afplay /System/Library/Sounds/Ping.aiff` hangs about 10 s, then prints `Error: AudioQueueStart failed ('stop')` and exits 1. `'stop'` = 0x73746F70 = `kAudioHardwareNotRunningError`.
- The same error appears in other apps. YouTube occasionally worked after moving the volume slider.
- coreaudiod log lines, repeated once per attempt:
  - `IsTimeRunning_Helper: Device <uuid> is not running.`
  - `IOWorkLoop: could not establish a timeline after waiting 10000000 microseconds`
- `StartIO` succeeds with a normal format, then 0 frames are consumed. The HDMI driver accepts the start command but never posts a clock timestamp.
- Not related: `Exclave...`, `BTAudio`, and `RTAID ... -120 dB` log lines (they just report silence).

## Quick check
```
afplay /System/Library/Sounds/Ping.aiff; echo "exit: $?"
/usr/bin/log show --last 2m --style compact --predicate 'process == "coreaudiod" AND eventMessage CONTAINS "could not establish a timeline"'
```
Exit 0 and no log lines only rules out Variant A below. Variant B (stuttering) passes this check, so also ask the user whether the Ping was audible and clean. macOS has no `timeout` command; note `log` must be called as `/usr/bin/log` under zsh.

## Variant B: audio plays but stutters or repeats (clock jitter)
Seen 2026-11-15, after 26 days of uptime, on a 1080p TV (device name `LCD`, `Television: Yes`).
- `afplay` exits 0 and there are no "timeline" errors, but a single Ping is heard 3 times and YouTube audio stutters with laggy video.
- coreaudiod logs `clockResetReason: TimeStampOutOfLine`, `issue_type: timecodeIssue`, plus repeated `Overload possibly due to safety violation` and `context is too far behind, updating write position by ...`.
- It looked like CPU overload (load average 25, 8.8 GB swap used, Docker VM and WindowServer busy), but the overload telemetry shows tiny `scheduler_latency` and `HAL_client_IO_duration` and 0 page faults. So the audio thread was not starved. The device clock was jumping.
- **Discriminating test (30 s):** switch output to MacBook Pro Speakers and replay. Clean there = HDMI clock problem, not load. This was clean.
- Noise to ignore: `VocalIsolation` exceptions, `ExclaveRecordingStateHandler`, `RTBuddy(DCP...)` OSLog lines.
- Lesson: do not blame load on the load average alone. Run the speaker test first.

## Variant A: no sound, `AudioQueueStart failed ('stop')`

## What did NOT help
- Setting bit depth / format
- Restarting coreaudiod
- Switching to a USB-C -> HDMI adapter (failed the same way as the built-in port)
- Changing the monitor from 75 Hz to 60 Hz (still failed)
- A plain restart. The problem persisted until the Mac was cold booted.

## What fixed it
A full cold boot with the HDMI cable unplugged:
1. Apple menu -> **Shut Down** (not Restart)
2. Unplug the HDMI cable from the Mac
3. Wait 30 seconds
4. Power on and log in, then plug the HDMI cable back in
5. Run the quick check above

After this, `afplay` exited 0 and the log was clean. The Mac had been up since Sep 9 (about 6 weeks) when it failed on Oct 20, 2026.

Not confirmed by the user: whether the Ping was actually audible from the monitor. If `afplay` exits 0 but there is no sound, check the monitor's volume / mute / audio-out jack setting.

## Working theory (unproven)
The display coprocessor (DCP) / HDMI audio path got stuck after long uptime. The failure sits below coreaudiod, which is why coreaudiod restarts and format changes did nothing. A cold boot re-initialises it. The 75 Hz non-standard timing theory was not supported, since 60 Hz alone did not fix it.

## Lighter fixes to try before a full reboot (UNTESTED, record the result here)
The user does not want to reboot every time. Try these in order, replaying a Ping and YouTube for 1-2 min after each (Variant B is intermittent, so one clean Ping proves nothing). Make sure the output is set to the HDMI device first; after a reboot it defaults to MacBook Pro Speakers.
1. Unplug the HDMI cable for 10 s, replug. Forces the link to retrain.
2. System Settings -> Displays: change the refresh rate or resolution of the HDMI display and back. Forces a mode set.
3. Put the Mac to sleep, wake it.
4. Restart coreaudiod: `sudo killall coreaudiod`. Did not help for Variant A in Oct 2026, unknown for Variant B.
5. Cold boot (below), which has fixed both variants so far.

Results log (add a line per attempt: date, variant, which step worked):
- (none yet)

## If it happens again, in order
1. Run the quick check to confirm the same signature.
2. Try the lighter fixes above, then cold boot as above. Cold boot fixed it both times.
3. If it recurs often, check `sysctl kern.boottime` for long uptime and shut down fully every few weeks.
4. Still failing after a cold boot: while switching output to the monitor, run
   `/usr/bin/log stream --predicate 'process == "kernel"' | grep -iE 'dcp|dptx|hdmi|audio'`
5. Rule out plug-ins: test in Safe Mode, or temporarily remove `MSTeamsAudioDevice.driver` (needs sudo, ask first).
6. Check `softwareupdate --history` for a recent macOS update (history up to the incident: 26.6.2 on Sep 3, so no update was involved this time).
7. File in Feedback Assistant with a sysdiagnose taken while it is failing (Ctrl+Opt+Shift+Cmd+.), mentioning "no timeline, 0 frames".
8. Workaround meanwhile: headphone jack, USB or Bluetooth audio, or AirPlay.

## History
- 2026-11-15: Variant B (stutter / repeated Ping) on the TV after 26 days uptime. Speaker test was clean, so HDMI clock fault. Cold boot fixed it (user confirmed YouTube on the TV played perfectly afterwards). Both incidents were about 4-6 weeks into an uptime run (Sep 9 to Oct 20, Oct 20 to Nov 15).
- 2026-10-20: Failure first seen in the log on Oct 20 (logs only reached back to Oct 19, so the true start is unknown). Diagnosed, 60 Hz tried (no effect), cold boot fixed it.
