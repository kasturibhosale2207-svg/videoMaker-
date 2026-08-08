import globalPluginHandler
import gui
import gui.settingsDialogs
import ui
import wx
import os
import json
import threading
import ctypes
import datetime
from ctypes import wintypes
import config
from scriptHandler import script
import shutil
import time


ADDON_DIR = os.path.dirname(__file__)
FFMPEG_PATH = os.path.abspath(os.path.join(ADDON_DIR, "..", "..", "ffmpeg", "ffmpeg.exe"))
FFPROBE_PATH = os.path.abspath(os.path.join(ADDON_DIR, "..", "..", "ffmpeg", "ffprobe.exe"))
FONT_PATH = r"C:\Windows\Fonts\arial.ttf"
LOG_PATH = os.path.join(os.environ["TEMP"], "videoMakerLog.txt")
PROJECTS_DIR = os.path.join(os.environ["USERPROFILE"], "Documents", "VideoMakerProjects")

SEE_MASK_NOCLOSEPROCESS = 0x00000040
SW_HIDE = 0

os.makedirs(PROJECTS_DIR, exist_ok=True)


def log(message):
	try:
		with open(LOG_PATH, "a", encoding="utf-8") as f:
			timestamp = datetime.datetime.now().strftime("%H:%M:%S")
			f.write(f"[{timestamp}] {message}\n")
	except OSError:
		pass


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

confspec = {
	"captionFontSize": "integer(default=48,min=12,max=200)",
	"captionPosition": "string(default=bottom)",
	"captionFontColor": "string(default=black)",
	"captionBoxColor": "string(default=white)",
	"photoFitMode": "string(default=blur)",
	"videoOrientation": "string(default=landscape)",
	"videoSizeTier": "string(default=hd)",
	"frameRate": "integer(default=25)",
	"kenBurnsEffect": "boolean(default=False)",
	"transitionType": "string(default=none)",
	"transitionDuration": "integer(default=1,min=0,max=3)",
	"qualityPreset": "string(default=medium)",
	"watermarkText": "string(default=)",
	"watermarkPosition": "string(default=bottom-right)",
	"runningTextFontSize": "integer(default=60,min=20,max=200)",
	"runningTextColor": "string(default=white)",
	"runningTextBgColor": "string(default=black)",
	"removeBackground": "boolean(default=False)",
	"runningTextStyle": "string(default=scroll)",
	"backgroundImage": "string(default=)",  # NEW: Custom background image path
	"backgroundMode": "string(default=black)",  # NEW: black, white, custom
}
config.conf.spec["videoMaker"] = confspec

POSITION_CHOICES = ["top", "center", "bottom"]
COLOR_CHOICES = ["black", "white", "yellow", "red", "cyan"]
BOX_COLOR_CHOICES = ["white", "black", "yellow", "gray"]
QUALITY_CHOICES = ["low (faster)", "medium (balanced)", "high (better quality)"]
WATERMARK_POSITION_CHOICES = ["top-left", "top-right", "bottom-left", "bottom-right", "center"]
BG_COLOR_CHOICES = ["black", "white", "blue", "darkslategray", "red"]
RUNNING_TEXT_STYLES = ["Scroll (left to right)", "Bounce (back and forth)", "Static (centered)"]
BACKGROUND_MODES = ["Black", "White", "Custom image"]

FIT_MODE_CHOICES = [
	("Blurred background (whole photo visible, no black bars)", "blur"),
	("Fill screen (crops photo edges to fill frame)", "fill"),
	("Fit whole photo (may show black bars)", "fit"),
]
ORIENTATION_CHOICES = [
	("16:9 (Landscape)", "landscape"),
	("9:16 (Portrait)", "portrait"),
	("1:1 (Square)", "square"),
]
SIZE_CHOICES = [
	("SD (smaller file)", "sd"),
	("HD", "hd"),
	("Full HD (largest file)", "fullhd"),
]
RESOLUTION_TABLE = {
	"landscape": {"sd": (854, 480), "hd": (1280, 720), "fullhd": (1920, 1080)},
	"portrait": {"sd": (480, 854), "hd": (720, 1280), "fullhd": (1080, 1920)},
	"square": {"sd": (480, 480), "hd": (720, 720), "fullhd": (1080, 1080)},
}
QUALITY_PRESETS = {
	"low": {"crf": 28, "preset": "veryfast"},
	"medium": {"crf": 23, "preset": "medium"},
	"high": {"crf": 18, "preset": "slow"},
}
TRANSITION_CHOICES = [
	("None", "none"),
	("Crossfade", "fade"),
	("White fade", "fadewhite"),
	("Black fade", "fadeblack"),
	("Blur fade", "hblur"),
	("Jump zoom", "zoomin"),
	("Slow zoom", "zoomin"),
	("Roll", "vertopen"),
	("TV shutoff", "circlecrop"),
	("Convex reveal", "circleopen"),
	("Camera film grain", "pixelize"),
	("Movement photo frame", "slideleft"),
	("Shutter", "radial"),
	("Tremble", "distance"),
	("Thrill dissolve", "dissolve"),
]

VIDEO_EXTS = (".mp4", ".avi", ".mov", ".mkv", ".webm", ".flv", ".wmv", ".m4v")


# ---------------------------------------------------------------------------
# Progress Dialog with Cancel/Pause/Resume
# ---------------------------------------------------------------------------

class VideoProgressDialog(wx.Dialog):
	def __init__(self, parent, title="Processing Video"):
		super().__init__(parent, title=title, size=(500, 200))
		
		self.cancelled = False
		self.paused = False
		self.isPaused = False  # Track pause state
		self.thread = None
		self.completed = False
		
		panel = wx.Panel(self)
		sizer = wx.BoxSizer(wx.VERTICAL)
		
		# Progress bar
		self.progressBar = wx.Gauge(panel, range=100, size=(450, 25))
		sizer.Add(self.progressBar, 0, wx.ALL | wx.CENTER, 10)
		
		# Status text
		self.statusText = wx.StaticText(panel, label="Initializing...")
		sizer.Add(self.statusText, 0, wx.ALL | wx.CENTER, 5)
		
		# Button row
		buttonSizer = wx.BoxSizer(wx.HORIZONTAL)
		
		self.pauseButton = wx.Button(panel, label="&Pause")
		self.pauseButton.Bind(wx.EVT_BUTTON, self.onPause)
		buttonSizer.Add(self.pauseButton, 0, wx.ALL, 5)
		
		self.resumeButton = wx.Button(panel, label="&Resume")
		self.resumeButton.Bind(wx.EVT_BUTTON, self.onResume)
		self.resumeButton.Disable()
		buttonSizer.Add(self.resumeButton, 0, wx.ALL, 5)
		
		self.cancelButton = wx.Button(panel, wx.ID_CANCEL, label="&Cancel")
		self.cancelButton.Bind(wx.EVT_BUTTON, self.onCancel)
		buttonSizer.Add(self.cancelButton, 0, wx.ALL, 5)
		
		sizer.Add(buttonSizer, 0, wx.ALL | wx.CENTER, 5)
		
		panel.SetSizer(sizer)
		self.Centre()
		
	def onPause(self, event):
		if not self.isPaused:
			self.isPaused = True
			self.pauseButton.Disable()
			self.resumeButton.Enable()
			self.statusText.SetLabel("Paused...")
			ui.message("Paused")
		
	def onResume(self, event):
		if self.isPaused:
			self.isPaused = False
			self.resumeButton.Disable()
			self.pauseButton.Enable()
			self.statusText.SetLabel("Resuming...")
			ui.message("Resumed")
		
	def onCancel(self, event):
		self.cancelled = True
		self.statusText.SetLabel("Cancelling...")
		ui.message("Cancelling...")
		
	def updateProgress(self, value, message=""):
		if not self.cancelled and not self.isPaused:
			wx.CallAfter(self.progressBar.SetValue, min(100, max(0, value)))
			if message:
				wx.CallAfter(self.statusText.SetLabel, message)
		return not self.cancelled and not self.isPaused


# ---------------------------------------------------------------------------
# Windows ShellExecute helper (avoids UIAccess unsigned-exe restriction)
# ---------------------------------------------------------------------------

class SHELLEXECUTEINFO(ctypes.Structure):
	_fields_ = [
		("cbSize", wintypes.DWORD), ("fMask", ctypes.c_ulong), ("hwnd", wintypes.HWND),
		("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR),
		("lpDirectory", wintypes.LPCWSTR), ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE),
		("lpIDList", ctypes.c_void_p), ("lpClass", wintypes.LPCWSTR), ("hKeyClass", wintypes.HKEY),
		("dwHotKey", wintypes.DWORD), ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE),
	]


def _shellExecuteRaw(exePath, paramString):
	log(f"Launching: {exePath} {paramString}")
	sei = SHELLEXECUTEINFO()
	sei.cbSize = ctypes.sizeof(sei)
	sei.fMask = SEE_MASK_NOCLOSEPROCESS
	sei.hwnd = None
	sei.lpVerb = "open"
	sei.lpFile = exePath
	sei.lpParameters = paramString
	sei.lpDirectory = None
	sei.nShow = SW_HIDE
	sei.hInstApp = None
	if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(sei)):
		raise OSError(f"Failed to launch {exePath}")
	if sei.hProcess:
		ctypes.windll.kernel32.WaitForSingleObject(sei.hProcess, 0xFFFFFFFF)
		exitCode = wintypes.DWORD()
		ctypes.windll.kernel32.GetExitCodeProcess(sei.hProcess, ctypes.byref(exitCode))
		ctypes.windll.kernel32.CloseHandle(sei.hProcess)
		log(f"Exit code: {exitCode.value}")
		return exitCode.value
	return 0


def runViaShell(exePath, args):
	params = " ".join(f'"{a}"' if " " in str(a) else str(a) for a in args)
	return _shellExecuteRaw(exePath, params)


def runViaShellRedirected(exePath, args, outFile):
	quotedArgs = " ".join(f'"{a}"' if " " in str(a) else str(a) for a in args)
	fullCmd = f'/c ""{exePath}" {quotedArgs} > "{outFile}" 2>&1"'
	return _shellExecuteRaw(r"C:\Windows\System32\cmd.exe", fullCmd)


# ---------------------------------------------------------------------------
# Media duration and info functions
# ---------------------------------------------------------------------------

def getMediaDuration(mediaPath):
	"""Get duration for both audio and video files."""
	outputFile = os.path.join(os.environ["TEMP"], "_vm_probe.json")
	if os.path.exists(outputFile):
		os.remove(outputFile)
	runViaShellRedirected(FFPROBE_PATH, [
		"-v", "error", "-show_entries", "format=duration", "-of", "json", mediaPath,
	], outputFile)
	if not os.path.exists(outputFile):
		raise RuntimeError("ffprobe did not produce output.")
	with open(outputFile, "r", encoding="utf-8") as f:
		raw = f.read()
	try:
		data = json.loads(raw)
	except json.JSONDecodeError:
		raise RuntimeError(f"Could not read media duration. ffprobe said: {raw[:300]}")
	os.remove(outputFile)
	return float(data["format"]["duration"])


def getVideoDuration(videoPath):
	return getMediaDuration(videoPath)


def getAudioDuration(audioPath):
	return getMediaDuration(audioPath)


# ---------------------------------------------------------------------------
# Background removal and processing
# ---------------------------------------------------------------------------

def removeImageBackground(inputPath, outputPath):
	"""Remove background from image using ffmpeg's colorkey filter."""
	settings = config.conf["videoMaker"]
	if not settings["removeBackground"]:
		shutil.copy2(inputPath, outputPath)
		return outputPath
	
	# Try to remove green background
	args = [
		"-y",
		"-i", inputPath,
		"-vf", "colorkey=0x00FF00:0.3:0.2",
		"-c:v", "libx264",
		"-pix_fmt", "yuv420p",
		outputPath
	]
	exitCode = runViaShell(FFMPEG_PATH, args)
	if exitCode != 0 or not os.path.exists(outputPath):
		log(f"Background removal failed, using original image")
		shutil.copy2(inputPath, outputPath)
	return outputPath


# ---------------------------------------------------------------------------
# Filter string helpers
# ---------------------------------------------------------------------------

def ffmpegSafePath(path):
	safe = path.replace("\\", "/")
	safe = safe.replace(":", "\\:")
	return safe


def escapeDrawtext(text):
	"""Properly escape text for ffmpeg drawtext filter."""
	# First escape backslashes and colons
	text = text.replace("\\", "\\\\\\\\")  # Four backslashes for ffmpeg
	text = text.replace(":", "\\:")
	text = text.replace("'", "\\\\'")  # Escape single quotes
	text = text.replace('"', '\\"')  # Escape double quotes
	text = text.replace("%", "\\%")
	text = text.replace("=", "\\=")
	text = text.replace(",", "\\,")
	text = text.replace(";", "\\;")
	# Remove any non-ASCII characters that might cause issues
	text = text.encode('ascii', 'ignore').decode('ascii')
	return text


def positionExpr(position):
	if position == "top":
		return "x=(w-text_w)/2:y=40"
	if position == "center":
		return "x=(w-text_w)/2:y=(h-text_h)/2"
	return "x=(w-text_w)/2:y=h-text_h-40"


def watermarkPositionExpr(position):
	positions = {
		"top-left": "x=10:y=10",
		"top-right": "x=w-text_w-10:y=10",
		"center": "x=(w-text_w)/2:y=(h-text_h)/2",
		"bottom-left": "x=10:y=h-text_h-10",
		"bottom-right": "x=w-text_w-10:y=h-text_h-10",
	}
	return positions.get(position, "x=w-text_w-10:y=h-text_h-10")


def buildPerPhotoFilterComplex(width, height, fitMode, kenBurns, durationFrames, captionSuffix, watermarkSuffix, bgMode, bgImage):
	"""Builds a filter_complex graph for one photo with background options."""
	lines = []
	
	# Handle background mode
	if bgMode == "custom" and bgImage and os.path.exists(bgImage):
		safeBg = ffmpegSafePath(bgImage)
		# Scale background to fill frame
		lines.append(f"[1:v]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}[bg]")
		lines.append(f"[0:v]scale={width}:{height}:force_original_aspect_ratio=decrease[fg]")
		lines.append("[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[base]")
	elif fitMode == "blur":
		lines.append("[0:v]split=2[orig][cpy]")
		lines.append(f"[cpy]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},gblur=sigma=20[bg]")
		lines.append(f"[orig]scale={width}:{height}:force_original_aspect_ratio=decrease[fg]")
		lines.append("[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[base]")
	elif fitMode == "fit":
		if bgMode == "white":
			lines.append(f"[0:v]scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=white,setsar=1[base]")
		else:  # black background
			lines.append(f"[0:v]scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1[base]")
	else:
		lines.append(f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1[base]")

	currentLabel = "base"
	if kenBurns:
		lines.append(f"[{currentLabel}]zoompan=z='min(zoom+0.0015,1.3)':d={durationFrames}:s={width}x{height}[kb]")
		currentLabel = "kb"
	if captionSuffix:
		lines.append(f"[{currentLabel}]drawtext={captionSuffix}[cap]")
		currentLabel = "cap"
	if watermarkSuffix:
		lines.append(f"[{currentLabel}]drawtext={watermarkSuffix}[wm]")
		currentLabel = "wm"
	lines.append(f"[{currentLabel}]null[vout]")
	return ";\n".join(lines)


def buildVideoClipFilterComplex(width, height, fitMode, kenBurns, durationFrames, captionSuffix, watermarkSuffix, bgMode, bgImage):
	"""Builds a filter_complex graph for one video clip with background options."""
	lines = []
	
	if bgMode == "custom" and bgImage and os.path.exists(bgImage):
		safeBg = ffmpegSafePath(bgImage)
		lines.append(f"[1:v]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}[bg]")
		lines.append(f"[0:v]scale={width}:{height}:force_original_aspect_ratio=decrease[fg]")
		lines.append("[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[base]")
	elif fitMode == "blur":
		lines.append("[0:v]split=2[orig][cpy]")
		lines.append(f"[cpy]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},gblur=sigma=20[bg]")
		lines.append(f"[orig]scale={width}:{height}:force_original_aspect_ratio=decrease[fg]")
		lines.append("[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[base]")
	elif fitMode == "fit":
		if bgMode == "white":
			lines.append(f"[0:v]scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=white,setsar=1[base]")
		else:
			lines.append(f"[0:v]scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1[base]")
	else:
		lines.append(f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1[base]")

	currentLabel = "base"
	if kenBurns:
		lines.append(f"[{currentLabel}]zoompan=z='min(zoom+0.0015,1.3)':d={durationFrames}:s={width}x{height}[kb]")
		currentLabel = "kb"
	if captionSuffix:
		lines.append(f"[{currentLabel}]drawtext={captionSuffix}[cap]")
		currentLabel = "cap"
	if watermarkSuffix:
		lines.append(f"[{currentLabel}]drawtext={watermarkSuffix}[wm]")
		currentLabel = "wm"
	lines.append(f"[{currentLabel}]null[vout]")
	return ";\n".join(lines)


# ---------------------------------------------------------------------------
# Video building (photo/video slideshow) with progress
# ---------------------------------------------------------------------------

def buildVideo(items, audioPath, outputPath, addCaptions, progressDialog):
	log("=== Starting build ===")
	settings = config.conf["videoMaker"]
	orientation = settings["videoOrientation"]
	sizeTier = settings["videoSizeTier"]
	width, height = RESOLUTION_TABLE.get(orientation, RESOLUTION_TABLE["landscape"]).get(sizeTier, (1280, 720))
	frameRate = settings["frameRate"]
	fontSize = settings["captionFontSize"]
	fontColor = settings["captionFontColor"]
	boxColor = settings["captionBoxColor"]
	position = settings["captionPosition"]
	fitMode = settings["photoFitMode"]
	kenBurns = settings["kenBurnsEffect"]
	transitionRealName = settings["transitionType"]
	transitionDuration = settings["transitionDuration"]
	qualityPreset = settings["qualityPreset"].split(" ")[0]
	watermarkText = settings["watermarkText"]
	watermarkPosition = settings["watermarkPosition"]
	quality = QUALITY_PRESETS.get(qualityPreset, QUALITY_PRESETS["medium"])
	safeFontPath = ffmpegSafePath(FONT_PATH)
	aspectRatio = f"{width}:{height}"
	bgMode = settings.get("backgroundMode", "black")
	bgImage = settings.get("backgroundImage", "")

	log(f"Orientation: {orientation}, size tier: {sizeTier}, resolution: {width}x{height}, fit mode: {fitMode}, bg: {bgMode}")

	if not os.path.exists(FFMPEG_PATH):
		raise RuntimeError(f"ffmpeg.exe not found at {FFMPEG_PATH}")
	if not os.path.exists(FFPROBE_PATH):
		raise RuntimeError(f"ffprobe.exe not found at {FFPROBE_PATH}")

	# Check for cancel
	if not progressDialog.updateProgress(0, "Reading audio length"):
		raise RuntimeError("Cancelled by user")
	
	audioDuration = getAudioDuration(audioPath)
	log(f"Audio duration: {audioDuration}")
	perItemDuration = audioDuration / len(items)
	durationFrames = max(1, int(perItemDuration * frameRate))

	useTransition = transitionRealName != "none" and len(items) > 1 and transitionDuration > 0
	if useTransition and transitionDuration >= perItemDuration:
		transitionDuration = max(0.2, perItemDuration * 0.3)
		log(f"Transition duration too long for item length, reduced to {transitionDuration}")

	tempDir = os.path.join(os.environ["TEMP"], "videoMakerTemp")
	os.makedirs(tempDir, exist_ok=True)

	clipPaths = []
	totalItems = len(items)
	
	for index, item in enumerate(items):
		# Check for cancel/pause
		if not progressDialog.updateProgress(int((index / totalItems) * 70), f"Processing item {index + 1} of {totalItems}"):
			raise RuntimeError("Cancelled by user")
		
		clipPath = os.path.join(tempDir, f"clip_{index:03d}.mp4")
		itemPath = item["path"]
		isVideo = itemPath.lower().endswith(VIDEO_EXTS)
		
		# Handle background removal for images
		if not isVideo and settings["removeBackground"]:
			log(f"Removing background from: {itemPath}")
			bgRemovedPath = os.path.join(tempDir, f"bg_removed_{index:03d}.png")
			removeImageBackground(itemPath, bgRemovedPath)
			itemPath = bgRemovedPath

		captionSuffix = ""
		if addCaptions and item["caption"].strip():
			safeText = escapeDrawtext(item["caption"].strip())
			posExpr = positionExpr(position)
			captionSuffix = (
				f"fontfile='{safeFontPath}':text='{safeText}':"
				f"fontsize={fontSize}:fontcolor={fontColor}:{posExpr}:"
				f"box=1:boxcolor={boxColor}@0.85:boxborderw=12"
			)

		watermarkSuffix = ""
		if watermarkText.strip():
			safeWatermark = escapeDrawtext(watermarkText.strip())
			wmPos = watermarkPositionExpr(watermarkPosition)
			watermarkSuffix = (
				f"fontfile='{safeFontPath}':text='{safeWatermark}':"
				f"fontsize=22:fontcolor=white:{wmPos}:box=1:boxcolor=black@0.5:boxborderw=6"
			)

		# Build filter complex with background support
		if isVideo:
			filterComplex = buildVideoClipFilterComplex(
				width, height, fitMode, kenBurns, durationFrames, captionSuffix, watermarkSuffix, bgMode, bgImage
			)
			videoDuration = getVideoDuration(itemPath)
			actualDuration = min(videoDuration, perItemDuration)
			
			filterScriptPath = os.path.join(tempDir, f"filter_{index:03d}.txt")
			with open(filterScriptPath, "w", encoding="utf-8") as f:
				f.write(filterComplex)

			args = ["-y"]
			if bgMode == "custom" and bgImage and os.path.exists(bgImage):
				args.extend(["-i", itemPath, "-i", bgImage])
			else:
				args.extend(["-i", itemPath])
			
			if videoDuration < perItemDuration:
				args.extend(["-stream_loop", "-1", "-t", str(perItemDuration)])
			else:
				args.extend(["-t", str(actualDuration)])
			
			args.extend([
				"-filter_complex_script", filterScriptPath,
				"-map", "[vout]",
				"-r", str(frameRate),
				"-aspect", aspectRatio,
				"-pix_fmt", "yuv420p",
				"-c:v", "libx264",
				"-crf", str(quality["crf"]),
				"-preset", quality["preset"],
				clipPath,
			])
		else:
			filterComplex = buildPerPhotoFilterComplex(
				width, height, fitMode, kenBurns, durationFrames, captionSuffix, watermarkSuffix, bgMode, bgImage
			)
			filterScriptPath = os.path.join(tempDir, f"filter_{index:03d}.txt")
			with open(filterScriptPath, "w", encoding="utf-8") as f:
				f.write(filterComplex)

			args = ["-y"]
			if bgMode == "custom" and bgImage and os.path.exists(bgImage):
				args.extend(["-loop", "1", "-i", itemPath, "-i", bgImage])
			else:
				args.extend(["-loop", "1", "-i", itemPath])
			
			args.extend([
				"-t", str(perItemDuration),
				"-filter_complex_script", filterScriptPath,
				"-map", "[vout]",
				"-r", str(frameRate),
				"-aspect", aspectRatio,
				"-pix_fmt", "yuv420p",
				"-c:v", "libx264",
				"-crf", str(quality["crf"]),
				"-preset", quality["preset"],
				clipPath,
			])

		exitCode = runViaShell(FFMPEG_PATH, args)
		try:
			os.remove(filterScriptPath)
		except OSError:
			pass
			
		if exitCode != 0 or not os.path.exists(clipPath):
			raise RuntimeError(f"ffmpeg failed processing item {index + 1} (exit code {exitCode}). Check {LOG_PATH}")
		clipPaths.append(clipPath)

	silentVideoPath = os.path.join(tempDir, "silent.mp4")

	if not progressDialog.updateProgress(80, "Building final video"):
		raise RuntimeError("Cancelled by user")

	if useTransition:
		buildWithTransitions(clipPaths, perItemDuration, transitionRealName, transitionDuration,
			width, height, frameRate, quality, aspectRatio, silentVideoPath, tempDir)
	else:
		listFilePath = os.path.join(tempDir, "concat_list.txt")
		with open(listFilePath, "w", encoding="utf-8") as f:
			for clip in clipPaths:
				f.write(f"file '{clip.replace(chr(92), '/')}'\n")
		exitCode = runViaShell(FFMPEG_PATH, [
			"-y", "-f", "concat", "-safe", "0", "-i", listFilePath,
			"-c", "copy", silentVideoPath,
		])
		if exitCode != 0 or not os.path.exists(silentVideoPath):
			raise RuntimeError(f"Failed to combine clips (exit code {exitCode}). Check {LOG_PATH}")
		try:
			os.remove(listFilePath)
		except OSError:
			pass

	if not progressDialog.updateProgress(90, "Adding audio"):
		raise RuntimeError("Cancelled by user")
		
	exitCode = runViaShell(FFMPEG_PATH, [
		"-y", "-i", silentVideoPath, "-i", audioPath,
		"-c:v", "copy", "-c:a", "aac", "-shortest", "-aspect", aspectRatio, outputPath,
	])
	if exitCode != 0 or not os.path.exists(outputPath):
		raise RuntimeError(f"Final video was not created (exit code {exitCode}). Check {LOG_PATH}")

	log(f"=== Build complete: {outputPath} ===")
	progressDialog.updateProgress(100, "Complete!")

	for clip in clipPaths:
		try:
			os.remove(clip)
		except OSError:
			pass
	try:
		os.remove(silentVideoPath)
	except OSError:
		pass


def buildWithTransitions(clipPaths, clipDuration, transitionName, transitionDuration,
		width, height, frameRate, quality, aspectRatio, outputPath, tempDir):
	numClips = len(clipPaths)
	filterLines = []
	prevLabel = "0:v"
	for i in range(1, numClips):
		offset = i * (clipDuration - transitionDuration)
		outLabel = "vout" if i == numClips - 1 else f"v{i}"
		filterLines.append(
			f"[{prevLabel}][{i}:v]xfade=transition={transitionName}:"
			f"duration={transitionDuration}:offset={offset:.3f}[{outLabel}]"
		)
		prevLabel = outLabel

	filterScriptPath = os.path.join(tempDir, "filter_complex.txt")
	with open(filterScriptPath, "w", encoding="utf-8") as f:
		f.write(";\n".join(filterLines))

	args = ["-y"]
	for clip in clipPaths:
		args.extend(["-i", clip])
	args.extend([
		"-filter_complex_script", filterScriptPath,
		"-map", "[vout]",
		"-r", str(frameRate),
		"-aspect", aspectRatio,
		"-pix_fmt", "yuv420p",
		"-c:v", "libx264",
		"-crf", str(quality["crf"]),
		"-preset", quality["preset"],
		outputPath,
	])
	exitCode = runViaShell(FFMPEG_PATH, args)
	if exitCode != 0 or not os.path.exists(outputPath):
		raise RuntimeError(f"Failed to build transitions (exit code {exitCode}). Check {LOG_PATH}")
	try:
		os.remove(filterScriptPath)
	except OSError:
		pass


# ---------------------------------------------------------------------------
# Running text (ticker) video with progress
# ---------------------------------------------------------------------------

def buildRunningTextVideo(text, audioPath, outputPath, progressDialog):
	log("=== Starting running text build ===")
	settings = config.conf["videoMaker"]
	orientation = settings["videoOrientation"]
	sizeTier = settings["videoSizeTier"]
	width, height = RESOLUTION_TABLE.get(orientation, RESOLUTION_TABLE["landscape"]).get(sizeTier, (1280, 720))
	frameRate = settings["frameRate"]
	fontSize = settings["runningTextFontSize"]
	fontColor = settings["runningTextColor"]
	bgColor = settings["runningTextBgColor"]
	qualityPreset = settings["qualityPreset"].split(" ")[0]
	quality = QUALITY_PRESETS.get(qualityPreset, QUALITY_PRESETS["medium"])
	safeFontPath = ffmpegSafePath(FONT_PATH)
	aspectRatio = f"{width}:{height}"
	textStyle = settings.get("runningTextStyle", "scroll")

	if not progressDialog.updateProgress(0, "Reading audio length"):
		raise RuntimeError("Cancelled by user")
	
	audioDuration = getAudioDuration(audioPath)
	log(f"Audio duration: {audioDuration}")

	oneLineText = " \u2022 ".join(line.strip() for line in text.splitlines() if line.strip())
	safeText = escapeDrawtext(oneLineText)

	# Different text animation styles
	if textStyle == "bounce":
		xExpr = f"w/2-text_w/2 + (w/2-text_w/2)*sin(2*PI*t/{audioDuration})"
	elif textStyle == "static":
		xExpr = f"(w-text_w)/2"
	else:  # scroll
		xExpr = f"w-(w+text_w)*(t/{audioDuration})"

	tempDir = os.path.join(os.environ["TEMP"], "videoMakerTemp")
	os.makedirs(tempDir, exist_ok=True)
	filterScriptPath = os.path.join(tempDir, "runningtext_filter.txt")
	
	# Add watermark if present
	watermarkText = settings["watermarkText"]
	watermarkSuffix = ""
	if watermarkText.strip():
		safeWatermark = escapeDrawtext(watermarkText.strip())
		wmPos = watermarkPositionExpr(settings["watermarkPosition"])
		watermarkSuffix = (
			f",drawtext=fontfile='{safeFontPath}':text='{safeWatermark}':"
			f"fontsize=22:fontcolor=white:{wmPos}:box=1:boxcolor=black@0.5:boxborderw=6"
		)
	
	filterText = (
		f"[0:v]drawtext=fontfile='{safeFontPath}':text='{safeText}':"
		f"fontsize={fontSize}:fontcolor={fontColor}:y=(h-text_h)/2:x={xExpr}{watermarkSuffix}[vout]"
	)
	with open(filterScriptPath, "w", encoding="utf-8") as f:
		f.write(filterText)

	if not progressDialog.updateProgress(50, "Rendering running text video"):
		raise RuntimeError("Cancelled by user")
		
	exitCode = runViaShell(FFMPEG_PATH, [
		"-y",
		"-f", "lavfi", "-i", f"color=c={bgColor}:s={width}x{height}:d={audioDuration}:r={frameRate}",
		"-i", audioPath,
		"-filter_complex_script", filterScriptPath,
		"-map", "[vout]", "-map", "1:a",
		"-c:v", "libx264", "-pix_fmt", "yuv420p",
		"-crf", str(quality["crf"]), "-preset", quality["preset"],
		"-c:a", "aac", "-shortest", "-aspect", aspectRatio,
		outputPath,
	])
	try:
		os.remove(filterScriptPath)
	except OSError:
		pass
	if exitCode != 0 or not os.path.exists(outputPath):
		raise RuntimeError(f"Failed to build running text video (exit code {exitCode}). Check {LOG_PATH}")
	
	log(f"=== Running text build complete: {outputPath} ===")
	progressDialog.updateProgress(100, "Complete!")


# ---------------------------------------------------------------------------
# Project save/load
# ---------------------------------------------------------------------------

def saveProject(projectName, items):
	projectPath = os.path.join(PROJECTS_DIR, f"{projectName}.json")
	data = {"name": projectName, "date": datetime.datetime.now().isoformat(), "items": items}
	with open(projectPath, "w", encoding="utf-8") as f:
		json.dump(data, f, indent=2, ensure_ascii=False)
	return projectPath


def loadProject(projectName):
	projectPath = os.path.join(PROJECTS_DIR, f"{projectName}.json")
	with open(projectPath, "r", encoding="utf-8") as f:
		return json.load(f)


def listProjects():
	if not os.path.isdir(PROJECTS_DIR):
		return []
	return [f[:-5] for f in os.listdir(PROJECTS_DIR) if f.endswith(".json")]


# ---------------------------------------------------------------------------
# Photo + caption selection dialog
# ---------------------------------------------------------------------------

IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")


class PhotoCaptionDialog(wx.Dialog):
	def __init__(self, parent):
		super().__init__(parent, title="Video Maker: Select Photos & Videos", size=(680, 780))
		self.items = []
		self.result = None
		self.projectName = ""
		settings = config.conf["videoMaker"]

		mainSizer = wx.BoxSizer(wx.VERTICAL)

		# Quick settings
		quickBox = wx.StaticBoxSizer(wx.VERTICAL, self, label="Quick video settings")
		quickHelper = gui.guiHelper.BoxSizerHelper(self, sizer=quickBox)

		orientationLabels = [label for label, key in ORIENTATION_CHOICES]
		self.orientationChoice = quickHelper.addLabeledControl("&Orientation:", wx.Choice, choices=orientationLabels)
		orientationIndex = next((i for i, (l, k) in enumerate(ORIENTATION_CHOICES) if k == settings["videoOrientation"]), 0)
		self.orientationChoice.SetSelection(orientationIndex)

		sizeLabels = [label for label, key in SIZE_CHOICES]
		self.sizeChoice = quickHelper.addLabeledControl("&Size:", wx.Choice, choices=sizeLabels)
		sizeIndex = next((i for i, (l, k) in enumerate(SIZE_CHOICES) if k == settings["videoSizeTier"]), 1)
		self.sizeChoice.SetSelection(sizeIndex)

		fitLabels = [label for label, key in FIT_MODE_CHOICES]
		self.fitModeChoice = quickHelper.addLabeledControl("&Display mode:", wx.Choice, choices=fitLabels)
		fitIndex = next((i for i, (l, k) in enumerate(FIT_MODE_CHOICES) if k == settings["photoFitMode"]), 0)
		self.fitModeChoice.SetSelection(fitIndex)

		transitionLabels = [label for label, real in TRANSITION_CHOICES]
		self.transitionChoice = quickHelper.addLabeledControl("&Transition:", wx.Choice, choices=transitionLabels)
		transitionIndex = next((i for i, (l, r) in enumerate(TRANSITION_CHOICES) if r == settings["transitionType"]), 0)
		self.transitionChoice.SetSelection(transitionIndex)

		# Background options
		bgBox = wx.StaticBoxSizer(wx.HORIZONTAL, self)
		bgBox.Add(wx.StaticText(self, label="Background:"), 0, wx.ALL | wx.CENTER, 5)
		
		self.bgModeChoice = wx.Choice(self, choices=BACKGROUND_MODES)
		bgModeIndex = 0
		currentBg = settings.get("backgroundMode", "black")
		if currentBg == "white":
			bgModeIndex = 1
		elif currentBg == "custom":
			bgModeIndex = 2
		self.bgModeChoice.SetSelection(bgModeIndex)
		bgBox.Add(self.bgModeChoice, 0, wx.ALL, 5)
		
		self.bgImageButton = wx.Button(self, label="Select bg image...")
		self.bgImageButton.Bind(wx.EVT_BUTTON, self.onSelectBgImage)
		bgBox.Add(self.bgImageButton, 0, wx.ALL, 5)
		
		self.bgImageLabel = wx.StaticText(self, label="")
		if settings.get("backgroundImage"):
			self.bgImageLabel.SetLabel(os.path.basename(settings["backgroundImage"]))
		bgBox.Add(self.bgImageLabel, 0, wx.ALL | wx.CENTER, 5)
		
		mainSizer.Add(bgBox, 0, wx.ALL | wx.EXPAND, 5)

		self.removeBgCheckbox = quickHelper.addItem(wx.CheckBox(self, label="&Remove green/blue background from photos"))
		self.removeBgCheckbox.SetValue(settings.get("removeBackground", False))

		mainSizer.Add(quickBox, 0, wx.ALL | wx.EXPAND, 5)

		# Media list management
		toolbarSizer = wx.BoxSizer(wx.HORIZONTAL)
		addButton = wx.Button(self, label="&Add photos...")
		addButton.Bind(wx.EVT_BUTTON, self.onAddPhotos)
		toolbarSizer.Add(addButton, 0, wx.ALL, 5)
		addFolderButton = wx.Button(self, label="Add &folder...")
		addFolderButton.Bind(wx.EVT_BUTTON, self.onAddFolder)
		toolbarSizer.Add(addFolderButton, 0, wx.ALL, 5)
		addVideoButton = wx.Button(self, label="Add &videos...")
		addVideoButton.Bind(wx.EVT_BUTTON, self.onAddVideos)
		toolbarSizer.Add(addVideoButton, 0, wx.ALL, 5)
		loadButton = wx.Button(self, label="&Load project...")
		loadButton.Bind(wx.EVT_BUTTON, self.onLoadProject)
		toolbarSizer.Add(loadButton, 0, wx.ALL, 5)
		saveButton = wx.Button(self, label="&Save project...")
		saveButton.Bind(wx.EVT_BUTTON, self.onSaveProject)
		toolbarSizer.Add(saveButton, 0, wx.ALL, 5)
		mainSizer.Add(toolbarSizer, 0)

		self.batchCaptionCheckbox = wx.CheckBox(self, label="Use &filenames as captions for newly added items")
		mainSizer.Add(self.batchCaptionCheckbox, 0, wx.ALL, 5)

		listLabel = wx.StaticText(self, label="&Selected items, in order:")
		mainSizer.Add(listLabel, 0, wx.LEFT | wx.TOP, 5)
		self.listBox = wx.ListBox(self, size=(630, 130))
		self.listBox.Bind(wx.EVT_LISTBOX, self.onSelectItem)
		mainSizer.Add(self.listBox, 0, wx.ALL | wx.EXPAND, 5)

		orderSizer = wx.BoxSizer(wx.HORIZONTAL)
		upButton = wx.Button(self, label="Move &up")
		upButton.Bind(wx.EVT_BUTTON, self.onMoveUp)
		downButton = wx.Button(self, label="Move &down")
		downButton.Bind(wx.EVT_BUTTON, self.onMoveDown)
		removeButton = wx.Button(self, label="&Remove selected")
		removeButton.Bind(wx.EVT_BUTTON, self.onRemove)
		clearButton = wx.Button(self, label="&Clear all")
		clearButton.Bind(wx.EVT_BUTTON, self.onClear)
		orderSizer.Add(upButton, 0, wx.ALL, 5)
		orderSizer.Add(downButton, 0, wx.ALL, 5)
		orderSizer.Add(removeButton, 0, wx.ALL, 5)
		orderSizer.Add(clearButton, 0, wx.ALL, 5)
		mainSizer.Add(orderSizer, 0)

		self.captionCheckbox = wx.CheckBox(self, label="&Burn captions into the video")
		self.captionCheckbox.SetValue(True)
		mainSizer.Add(self.captionCheckbox, 0, wx.ALL, 5)

		captionLabel = wx.StaticText(self, label="C&aption for the selected item:")
		mainSizer.Add(captionLabel, 0, wx.LEFT | wx.TOP, 5)
		self.captionEdit = wx.TextCtrl(self, size=(630, -1))
		mainSizer.Add(self.captionEdit, 0, wx.ALL | wx.EXPAND, 5)

		setCaptionButton = wx.Button(self, label="&Set caption for selected item")
		setCaptionButton.Bind(wx.EVT_BUTTON, self.onSetCaption)
		mainSizer.Add(setCaptionButton, 0, wx.ALL, 5)

		buttonSizer = wx.StdDialogButtonSizer()
		okButton = wx.Button(self, wx.ID_OK, label="&OK")
		cancelButton = wx.Button(self, wx.ID_CANCEL, label="&Cancel")
		okButton.Bind(wx.EVT_BUTTON, self.onOk)
		buttonSizer.AddButton(okButton)
		buttonSizer.AddButton(cancelButton)
		buttonSizer.Realize()
		mainSizer.Add(buttonSizer, 0, wx.ALL | wx.ALIGN_RIGHT, 10)

		self.SetSizerAndFit(mainSizer)

	def onSelectBgImage(self, event):
		dialog = wx.FileDialog(self, "Select background image", wildcard="Image files (*.jpg;*.jpeg;*.png;*.bmp)|*.jpg;*.jpeg;*.png;*.bmp", style=wx.FD_OPEN)
		if dialog.ShowModal() == wx.ID_OK:
			path = dialog.GetPath()
			config.conf["videoMaker"]["backgroundImage"] = path
			self.bgImageLabel.SetLabel(os.path.basename(path))
			ui.message(f"Background image selected: {os.path.basename(path)}")

	def refreshList(self):
		self.listBox.Clear()
		for item in self.items:
			name = os.path.basename(item["path"])
			isVideo = item["path"].lower().endswith(VIDEO_EXTS)
			mediaType = "[VIDEO] " if isVideo else "[PHOTO] "
			if item["caption"]:
				preview = item["caption"][:30] + ("..." if len(item["caption"]) > 30 else "")
				label = f"{mediaType}{name} \u2014 {preview}"
			else:
				label = f"{mediaType}{name}"
			self.listBox.Append(label)

	def onAddPhotos(self, event):
		wildcard = "Image files (*.jpg;*.jpeg;*.png;*.bmp;*.webp)|*.jpg;*.jpeg;*.png;*.bmp;*.webp"
		dialog = wx.FileDialog(self, "Select photos", wildcard=wildcard, style=wx.FD_OPEN | wx.FD_MULTIPLE)
		if dialog.ShowModal() == wx.ID_OK:
			useNames = self.batchCaptionCheckbox.GetValue()
			for path in dialog.GetPaths():
				caption = os.path.splitext(os.path.basename(path))[0] if useNames else ""
				self.items.append({"path": path, "caption": caption})
			self.refreshList()
			ui.message(f"{len(dialog.GetPaths())} photos added")

	def onAddVideos(self, event):
		wildcard = "Video files (*.mp4;*.avi;*.mov;*.mkv;*.webm;*.flv;*.wmv)|*.mp4;*.avi;*.mov;*.mkv;*.webm;*.flv;*.wmv"
		dialog = wx.FileDialog(self, "Select videos", wildcard=wildcard, style=wx.FD_OPEN | wx.FD_MULTIPLE)
		if dialog.ShowModal() == wx.ID_OK:
			useNames = self.batchCaptionCheckbox.GetValue()
			for path in dialog.GetPaths():
				caption = os.path.splitext(os.path.basename(path))[0] if useNames else ""
				self.items.append({"path": path, "caption": caption})
			self.refreshList()
			ui.message(f"{len(dialog.GetPaths())} videos added")

	def onAddFolder(self, event):
		dialog = wx.DirDialog(self, "Select folder with media files")
		if dialog.ShowModal() == wx.ID_OK:
			folder = dialog.GetPath()
			useNames = self.batchCaptionCheckbox.GetValue()
			count = 0
			for fileName in sorted(os.listdir(folder)):
				lowerName = fileName.lower()
				if lowerName.endswith(IMAGE_EXTS) or lowerName.endswith(VIDEO_EXTS):
					path = os.path.join(folder, fileName)
					caption = os.path.splitext(fileName)[0] if useNames else ""
					self.items.append({"path": path, "caption": caption})
					count += 1
			self.refreshList()
			ui.message(f"{count} media files added from folder")

	def onSelectItem(self, event):
		index = self.listBox.GetSelection()
		if index != wx.NOT_FOUND:
			self.captionEdit.SetValue(self.items[index]["caption"])

	def onSetCaption(self, event):
		index = self.listBox.GetSelection()
		if index == wx.NOT_FOUND:
			ui.message("No item selected")
			return
		self.items[index]["caption"] = self.captionEdit.GetValue()
		self.refreshList()
		self.listBox.SetSelection(index)
		ui.message("Caption set")

	def onMoveUp(self, event):
		index = self.listBox.GetSelection()
		if index == wx.NOT_FOUND or index == 0:
			return
		self.items[index - 1], self.items[index] = self.items[index], self.items[index - 1]
		self.refreshList()
		self.listBox.SetSelection(index - 1)

	def onMoveDown(self, event):
		index = self.listBox.GetSelection()
		if index == wx.NOT_FOUND or index >= len(self.items) - 1:
			return
		self.items[index + 1], self.items[index] = self.items[index], self.items[index + 1]
		self.refreshList()
		self.listBox.SetSelection(index + 1)

	def onRemove(self, event):
		index = self.listBox.GetSelection()
		if index == wx.NOT_FOUND:
			return
		del self.items[index]
		self.refreshList()
		ui.message("Item removed")

	def onClear(self, event):
		if self.items and wx.MessageBox("Clear all items?", "Confirm", wx.YES_NO | wx.ICON_QUESTION) == wx.YES:
			self.items = []
			self.refreshList()
			ui.message("All items cleared")

	def onLoadProject(self, event):
		projects = listProjects()
		if not projects:
			ui.message("No saved projects found")
			return
		dialog = wx.SingleChoiceDialog(self, "Select project to load:", "Load Project", projects)
		if dialog.ShowModal() == wx.ID_OK:
			name = dialog.GetStringSelection()
			try:
				data = loadProject(name)
				self.items = data["items"]
				self.projectName = data["name"]
				self.refreshList()
				ui.message(f"Project '{name}' loaded with {len(self.items)} items")
			except Exception as e:
				ui.message(f"Error loading project: {e}")

	def onSaveProject(self, event):
		if not self.items:
			ui.message("No items to save")
			return
		dialog = wx.TextEntryDialog(self, "Enter project name:", "Save Project", self.projectName or "MyProject")
		if dialog.ShowModal() == wx.ID_OK:
			name = dialog.GetValue().strip()
			if not name:
				ui.message("Project name cannot be empty")
				return
			try:
				saveProject(name, self.items)
				self.projectName = name
				ui.message(f"Project saved as '{name}'")
			except Exception as e:
				ui.message(f"Error saving project: {e}")

	def onOk(self, event):
		if not self.items:
			ui.message("Please add at least one photo or video")
			return
		# Save quick settings back to config
		settings = config.conf["videoMaker"]
		settings["videoOrientation"] = ORIENTATION_CHOICES[self.orientationChoice.GetSelection()][1]
		settings["videoSizeTier"] = SIZE_CHOICES[self.sizeChoice.GetSelection()][1]
		settings["photoFitMode"] = FIT_MODE_CHOICES[self.fitModeChoice.GetSelection()][1]
		settings["transitionType"] = TRANSITION_CHOICES[self.transitionChoice.GetSelection()][1]
		settings["removeBackground"] = self.removeBgCheckbox.GetValue()
		
		bgMode = self.bgModeChoice.GetStringSelection().lower()
		if "white" in bgMode:
			settings["backgroundMode"] = "white"
		elif "custom" in bgMode:
			settings["backgroundMode"] = "custom"
		else:
			settings["backgroundMode"] = "black"

		self.result = {"items": self.items, "addCaptions": self.captionCheckbox.GetValue()}
		self.EndModal(wx.ID_OK)


# ---------------------------------------------------------------------------
# Running text dialog
# ---------------------------------------------------------------------------

class RunningTextDialog(wx.Dialog):
	def __init__(self, parent):
		super().__init__(parent, title="Video Maker: Running Text Video", size=(600, 500))
		self.audioPath = None
		self.result = None
		settings = config.conf["videoMaker"]

		mainSizer = wx.BoxSizer(wx.VERTICAL)

		textLabel = wx.StaticText(self, label="&Text to scroll across the screen:")
		mainSizer.Add(textLabel, 0, wx.LEFT | wx.TOP, 5)
		self.textEdit = wx.TextCtrl(self, size=(560, 100), style=wx.TE_MULTILINE)
		mainSizer.Add(self.textEdit, 0, wx.ALL | wx.EXPAND, 5)

		audioButton = wx.Button(self, label="&Select audio file...")
		audioButton.Bind(wx.EVT_BUTTON, self.onSelectAudio)
		mainSizer.Add(audioButton, 0, wx.ALL, 5)
		self.audioLabel = wx.StaticText(self, label="No audio selected")
		mainSizer.Add(self.audioLabel, 0, wx.ALL, 5)

		styleLabel = wx.StaticText(self, label="&Text animation style:")
		mainSizer.Add(styleLabel, 0, wx.LEFT | wx.TOP, 5)
		self.styleChoice = wx.Choice(self, choices=RUNNING_TEXT_STYLES)
		styleIndex = 0
		currentStyle = settings.get("runningTextStyle", "scroll")
		for i, style in enumerate(RUNNING_TEXT_STYLES):
			if style.lower().startswith(currentStyle):
				styleIndex = i
				break
		self.styleChoice.SetSelection(styleIndex)
		mainSizer.Add(self.styleChoice, 0, wx.ALL, 5)
		
		colorLabel = wx.StaticText(self, label="&Text color:")
		mainSizer.Add(colorLabel, 0, wx.LEFT | wx.TOP, 5)
		self.colorChoice = wx.Choice(self, choices=COLOR_CHOICES)
		self.colorChoice.SetStringSelection(settings["runningTextColor"])
		mainSizer.Add(self.colorChoice, 0, wx.ALL, 5)

		bgLabel = wx.StaticText(self, label="&Background color:")
		mainSizer.Add(bgLabel, 0, wx.LEFT | wx.TOP, 5)
		self.bgChoice = wx.Choice(self, choices=BG_COLOR_CHOICES)
		self.bgChoice.SetStringSelection(settings["runningTextBgColor"])
		mainSizer.Add(self.bgChoice, 0, wx.ALL, 5)

		sizeLabel = wx.StaticText(self, label="&Font size:")
		mainSizer.Add(sizeLabel, 0, wx.LEFT | wx.TOP, 5)
		self.fontSizeCtrl = wx.SpinCtrl(self, min=20, max=200)
		self.fontSizeCtrl.SetValue(settings["runningTextFontSize"])
		mainSizer.Add(self.fontSizeCtrl, 0, wx.ALL, 5)

		buttonSizer = wx.StdDialogButtonSizer()
		okButton = wx.Button(self, wx.ID_OK, label="&OK")
		cancelButton = wx.Button(self, wx.ID_CANCEL, label="&Cancel")
		okButton.Bind(wx.EVT_BUTTON, self.onOk)
		buttonSizer.AddButton(okButton)
		buttonSizer.AddButton(cancelButton)
		buttonSizer.Realize()
		mainSizer.Add(buttonSizer, 0, wx.ALL | wx.ALIGN_RIGHT, 10)

		self.SetSizerAndFit(mainSizer)

	def onSelectAudio(self, event):
		dialog = wx.FileDialog(
			self, "Select audio file", wildcard="Audio files (*.mp3;*.wav)|*.mp3;*.wav", style=wx.FD_OPEN
		)
		if dialog.ShowModal() == wx.ID_OK:
			self.audioPath = dialog.GetPath()
			self.audioLabel.SetLabel(f"Audio: {os.path.basename(self.audioPath)}")
			ui.message(f"Audio selected: {os.path.basename(self.audioPath)}")

	def onOk(self, event):
		text = self.textEdit.GetValue().strip()
		if not text:
			ui.message("Please type some text")
			return
		if not self.audioPath:
			ui.message("Please select an audio file")
			return
		settings = config.conf["videoMaker"]
		settings["runningTextColor"] = self.colorChoice.GetStringSelection()
		settings["runningTextBgColor"] = self.bgChoice.GetStringSelection()
		settings["runningTextFontSize"] = self.fontSizeCtrl.GetValue()
		
		selectedStyle = self.styleChoice.GetStringSelection()
		if selectedStyle.startswith("Bounce"):
			settings["runningTextStyle"] = "bounce"
		elif selectedStyle.startswith("Static"):
			settings["runningTextStyle"] = "static"
		else:
			settings["runningTextStyle"] = "scroll"
		
		self.result = {"text": text, "audioPath": self.audioPath}
		self.EndModal(wx.ID_OK)


# ---------------------------------------------------------------------------
# Settings panel
# ---------------------------------------------------------------------------

class VideoMakerSettingsPanel(gui.settingsDialogs.SettingsPanel):
	title = "Video Maker"

	def makeSettings(self, settingsSizer):
		helper = gui.guiHelper.BoxSizerHelper(self, sizer=settingsSizer)
		settings = config.conf["videoMaker"]

		fitLabels = [label for label, key in FIT_MODE_CHOICES]
		self.fitModeChoice = helper.addLabeledControl("Photo &display mode:", wx.Choice, choices=fitLabels)
		fitIndex = next((i for i, (l, k) in enumerate(FIT_MODE_CHOICES) if k == settings["photoFitMode"]), 0)
		self.fitModeChoice.SetSelection(fitIndex)

		orientationLabels = [label for label, key in ORIENTATION_CHOICES]
		self.orientationChoice = helper.addLabeledControl("Video &orientation:", wx.Choice, choices=orientationLabels)
		orientationIndex = next((i for i, (l, k) in enumerate(ORIENTATION_CHOICES) if k == settings["videoOrientation"]), 0)
		self.orientationChoice.SetSelection(orientationIndex)

		sizeLabels = [label for label, key in SIZE_CHOICES]
		self.sizeChoice = helper.addLabeledControl("Video &size:", wx.Choice, choices=sizeLabels)
		sizeIndex = next((i for i, (l, k) in enumerate(SIZE_CHOICES) if k == settings["videoSizeTier"]), 1)
		self.sizeChoice.SetSelection(sizeIndex)

		self.kenBurnsCheckbox = helper.addItem(wx.CheckBox(self, label="Enable &Ken Burns zoom effect"))
		self.kenBurnsCheckbox.SetValue(settings["kenBurnsEffect"])

		transitionLabels = [label for label, real in TRANSITION_CHOICES]
		self.transitionChoice = helper.addLabeledControl("&Transition between photos:", wx.Choice, choices=transitionLabels)
		transitionIndex = next((i for i, (l, r) in enumerate(TRANSITION_CHOICES) if r == settings["transitionType"]), 0)
		self.transitionChoice.SetSelection(transitionIndex)

		self.transitionDurationCtrl = helper.addLabeledControl("Transition &duration (seconds):", wx.SpinCtrl, min=0, max=3)
		self.transitionDurationCtrl.SetValue(settings["transitionDuration"])

		self.positionChoice = helper.addLabeledControl("Caption &position:", wx.Choice, choices=POSITION_CHOICES)
		self.positionChoice.SetStringSelection(settings["captionPosition"])

		self.colorChoice = helper.addLabeledControl("Caption &text color:", wx.Choice, choices=COLOR_CHOICES)
		self.colorChoice.SetStringSelection(settings["captionFontColor"])

		self.boxColorChoice = helper.addLabeledControl("Caption &background color:", wx.Choice, choices=BOX_COLOR_CHOICES)
		self.boxColorChoice.SetStringSelection(settings["captionBoxColor"])

		self.fontSizeCtrl = helper.addLabeledControl("Caption &font size:", wx.SpinCtrl, min=12, max=200)
		self.fontSizeCtrl.SetValue(settings["captionFontSize"])

		self.qualityChoice = helper.addLabeledControl("&Quality:", wx.Choice, choices=QUALITY_CHOICES)
		currentQuality = settings["qualityPreset"]
		qualityIndex = 1
		for i, label in enumerate(QUALITY_CHOICES):
			if label.startswith(currentQuality):
				qualityIndex = i
		self.qualityChoice.SetSelection(qualityIndex)

		self.watermarkTextCtrl = helper.addLabeledControl("&Watermark text (leave blank for none):", wx.TextCtrl)
		self.watermarkTextCtrl.SetValue(settings["watermarkText"])

		self.watermarkPositionChoice = helper.addLabeledControl("Watermark p&osition:", wx.Choice, choices=WATERMARK_POSITION_CHOICES)
		self.watermarkPositionChoice.SetStringSelection(settings["watermarkPosition"])

		self.removeBgCheckbox = helper.addItem(wx.CheckBox(self, label="Enable background removal for photos"))
		self.removeBgCheckbox.SetValue(settings.get("removeBackground", False))
		
		# Background mode
		bgLabels = BACKGROUND_MODES
		self.bgModeChoice = helper.addLabeledControl("Background &mode:", wx.Choice, choices=bgLabels)
		currentBg = settings.get("backgroundMode", "black")
		bgIndex = 0
		if currentBg == "white":
			bgIndex = 1
		elif currentBg == "custom":
			bgIndex = 2
		self.bgModeChoice.SetSelection(bgIndex)
		
		styleLabels = [label for label in RUNNING_TEXT_STYLES]
		self.runningTextStyleChoice = helper.addLabeledControl("Running text &style:", wx.Choice, choices=styleLabels)
		currentStyle = settings.get("runningTextStyle", "scroll")
		styleIndex = 0
		for i, label in enumerate(RUNNING_TEXT_STYLES):
			if label.lower().startswith(currentStyle):
				styleIndex = i
				break
		self.runningTextStyleChoice.SetSelection(styleIndex)

	def onSave(self):
		settings = config.conf["videoMaker"]
		settings["photoFitMode"] = FIT_MODE_CHOICES[self.fitModeChoice.GetSelection()][1]
		settings["videoOrientation"] = ORIENTATION_CHOICES[self.orientationChoice.GetSelection()][1]
		settings["videoSizeTier"] = SIZE_CHOICES[self.sizeChoice.GetSelection()][1]
		settings["kenBurnsEffect"] = self.kenBurnsCheckbox.GetValue()
		settings["transitionType"] = TRANSITION_CHOICES[self.transitionChoice.GetSelection()][1]
		settings["transitionDuration"] = self.transitionDurationCtrl.GetValue()
		settings["captionPosition"] = self.positionChoice.GetStringSelection()
		settings["captionFontColor"] = self.colorChoice.GetStringSelection()
		settings["captionBoxColor"] = self.boxColorChoice.GetStringSelection()
		settings["captionFontSize"] = self.fontSizeCtrl.GetValue()
		settings["qualityPreset"] = QUALITY_CHOICES[self.qualityChoice.GetSelection()].split(" ")[0]
		settings["watermarkText"] = self.watermarkTextCtrl.GetValue()
		settings["watermarkPosition"] = self.watermarkPositionChoice.GetStringSelection()
		settings["removeBackground"] = self.removeBgCheckbox.GetValue()
		
		bgMode = self.bgModeChoice.GetStringSelection().lower()
		if "white" in bgMode:
			settings["backgroundMode"] = "white"
		elif "custom" in bgMode:
			settings["backgroundMode"] = "custom"
		else:
			settings["backgroundMode"] = "black"
		
		selectedStyle = self.runningTextStyleChoice.GetStringSelection()
		if selectedStyle.startswith("Bounce"):
			settings["runningTextStyle"] = "bounce"
		elif selectedStyle.startswith("Static"):
			settings["runningTextStyle"] = "static"
		else:
			settings["runningTextStyle"] = "scroll"


# ---------------------------------------------------------------------------
# Global plugin
# ---------------------------------------------------------------------------

class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		gui.settingsDialogs.NVDASettingsDialog.categoryClasses.append(VideoMakerSettingsPanel)

	def terminate(self, *args, **kwargs):
		super().terminate(*args, **kwargs)
		if VideoMakerSettingsPanel in gui.settingsDialogs.NVDASettingsDialog.categoryClasses:
			gui.settingsDialogs.NVDASettingsDialog.categoryClasses.remove(VideoMakerSettingsPanel)

	@script(
		description="Create a video from photos/videos and audio, with optional captions",
		gesture="kb:NVDA+shift+3",
		category="Video Maker"
	)
	def script_createVideo(self, gesture):
		wx.CallAfter(self.runPhotoWizard)

	@script(
		description="Create a running text video from typed text and audio",
		gesture="kb:NVDA+shift+4",
		category="Video Maker"
	)
	def script_createRunningTextVideo(self, gesture):
		wx.CallAfter(self.runRunningTextWizard)

	def runPhotoWizard(self):
		photoDialog = PhotoCaptionDialog(gui.mainFrame)
		if photoDialog.ShowModal() != wx.ID_OK or photoDialog.result is None:
			ui.message("Cancelled")
			return
		items = photoDialog.result["items"]
		addCaptions = photoDialog.result["addCaptions"]

		audioDialog = wx.FileDialog(
			gui.mainFrame, "Select audio file",
			wildcard="Audio files (*.mp3;*.wav)|*.mp3;*.wav",
			style=wx.FD_OPEN
		)
		if audioDialog.ShowModal() != wx.ID_OK:
			ui.message("Cancelled")
			return
		audioPath = audioDialog.GetPath()

		saveDialog = wx.FileDialog(
			gui.mainFrame, "Save video as",
			wildcard="MP4 file (*.mp4)|*.mp4",
			style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT
		)
		if saveDialog.ShowModal() != wx.ID_OK:
			ui.message("Cancelled")
			return
		outputPath = saveDialog.GetPath()

		# Show progress dialog
		progressDialog = VideoProgressDialog(gui.mainFrame, "Creating Video")
		progressDialog.Show()
		
		thread = threading.Thread(
			target=self._runPhotoBuild, 
			args=(items, audioPath, outputPath, addCaptions, progressDialog),
			daemon=True
		)
		progressDialog.thread = thread
		thread.start()
		
		# Wait for thread to complete or dialog to be closed
		while thread.is_alive():
			wx.Yield()
			time.sleep(0.1)
		
		if progressDialog.cancelled:
			ui.message("Video creation cancelled")
			# Try to clean up partial output
			try:
				if os.path.exists(outputPath):
					os.remove(outputPath)
			except:
				pass
		else:
			ui.message(f"Video created successfully at {outputPath}")
		
		progressDialog.Destroy()

	def runRunningTextWizard(self):
		dialog = RunningTextDialog(gui.mainFrame)
		if dialog.ShowModal() != wx.ID_OK or dialog.result is None:
			ui.message("Cancelled")
			return
		text = dialog.result["text"]
		audioPath = dialog.result["audioPath"]

		saveDialog = wx.FileDialog(
			gui.mainFrame, "Save video as",
			wildcard="MP4 file (*.mp4)|*.mp4",
			style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT
		)
		if saveDialog.ShowModal() != wx.ID_OK:
			ui.message("Cancelled")
			return
		outputPath = saveDialog.GetPath()

		# Show progress dialog
		progressDialog = VideoProgressDialog(gui.mainFrame, "Creating Running Text Video")
		progressDialog.Show()
		
		thread = threading.Thread(
			target=self._runRunningTextBuild, 
			args=(text, audioPath, outputPath, progressDialog),
			daemon=True
		)
		progressDialog.thread = thread
		thread.start()
		
		# Wait for thread to complete or dialog to be closed
		while thread.is_alive():
			wx.Yield()
			time.sleep(0.1)
		
		if progressDialog.cancelled:
			ui.message("Video creation cancelled")
			try:
				if os.path.exists(outputPath):
					os.remove(outputPath)
			except:
				pass
		else:
			ui.message(f"Video created successfully at {outputPath}")
		
		progressDialog.Destroy()

	def _runPhotoBuild(self, items, audioPath, outputPath, addCaptions, progressDialog):
		try:
			buildVideo(items, audioPath, outputPath, addCaptions, progressDialog)
			if progressDialog.cancelled:
				log("Build was cancelled")
		except Exception as e:
			log(f"ERROR: {e}")
			wx.CallAfter(ui.message, f"Error creating video: {e}")
			wx.CallAfter(progressDialog.Destroy)

	def _runRunningTextBuild(self, text, audioPath, outputPath, progressDialog):
		try:
			buildRunningTextVideo(text, audioPath, outputPath, progressDialog)
			if progressDialog.cancelled:
				log("Build was cancelled")
		except Exception as e:
			log(f"ERROR: {e}")
			wx.CallAfter(ui.message, f"Error creating video: {e}")
			wx.CallAfter(progressDialog.Destroy)