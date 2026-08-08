<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Video Maker Add-on Documentation</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            line-height: 1.6;
        }
        h1, h2, h3 {
            color: #2c3e50;
        }
        .shortcut {
            background: #f0f0f0;
            padding: 2px 8px;
            border-radius: 4px;
            font-weight: bold;
            font-family: monospace;
        }
        .feature-list {
            list-style-type: none;
            padding: 0;
        }
        .feature-list li {
            padding: 8px 0;
            border-bottom: 1px solid #eee;
        }
        .feature-list li:before {
            content: "✓ ";
            color: #27ae60;
        }
        .note {
            background: #fff3cd;
            border-left: 4px solid #ffc107;
            padding: 12px;
            margin: 16px 0;
        }
        .warning {
            background: #f8d7da;
            border-left: 4px solid #dc3545;
            padding: 12px;
            margin: 16px 0;
        }
    </style>
</head>
<body>
    <h1>Video Maker Add-on</h1>
    <p><strong>Version 1.0.0</strong></p>
    <p>Create professional videos with ease! This NVDA add-on allows you to create slideshow videos from photos and videos with audio, as well as running text/ticker videos.</p>

    <h2>Keyboard Shortcuts</h2>
    <ul>
        <li><span class="shortcut">NVDA+Shift+3</span> - Create video from photos/videos and audio</li>
        <li><span class="shortcut">NVDA+Shift+4</span> - Create running text video</li>
    </ul>

    <h2>Features</h2>
    <ul class="feature-list">
        <li><strong>Photo/Video Slideshow:</strong> Combine photos and videos into a single video with audio</li>
        <li><strong>Captions:</strong> Add captions to individual photos and videos</li>
        <li><strong>Running Text:</strong> Create scrolling, bouncing, or static text videos with audio</li>
        <li><strong>Transitions:</strong> Various transitions between clips (crossfade, zoom, roll, etc.)</li>
        <li><strong>Background Removal:</strong> Remove green/blue backgrounds from photos</li>
        <li><strong>Custom Backgrounds:</strong> Black, white, or custom image background</li>
        <li><strong>Ken Burns Effect:</strong> Zoom effect on photos</li>
        <li><strong>Watermark:</strong> Add text watermark to your videos</li>
        <li><strong>Project Management:</strong> Save and load projects</li>
        <li><strong>Progress Dialog:</strong> Pause, resume, or cancel video creation</li>
        <li><strong>Quality Settings:</strong> SD, HD, or Full HD output</li>
    </ul>

    <h2>Requirements</h2>
    <div class="warning">
        <strong>Important:</strong> This add-on requires ffmpeg to be installed in the add-on directory.
        <br><br>
        Place the following files in the <code>ffmpeg</code> folder within the add-on directory:
        <ul>
            <li><code>ffmpeg.exe</code></li>
            <li><code>ffprobe.exe</code></li>
        </ul>
        You can download ffmpeg from <a href="https://ffmpeg.org/download.html">ffmpeg.org</a>.
    </div>

    <h2>How to Use</h2>
    <h3>Creating a Photo/Video Slideshow</h3>
    <ol>
        <li>Press <span class="shortcut">NVDA+Shift+3</span></li>
        <li>Add photos and videos using the buttons:
            <ul>
                <li><strong>Add photos:</strong> Select image files</li>
                <li><strong>Add videos:</strong> Select video files</li>
                <li><strong>Add folder:</strong> Add all media from a folder</li>
            </ul>
        </li>
        <li>Set captions for each item if desired</li>
        <li>Configure quick settings (orientation, size, transitions, background, etc.)</li>
        <li>Click OK</li>
        <li>Select an audio file</li>
        <li>Choose where to save the video</li>
        <li>Wait for the progress dialog to complete</li>
    </ol>

    <h3>Creating a Running Text Video</h3>
    <ol>
        <li>Press <span class="shortcut">NVDA+Shift+4</span></li>
        <li>Type or paste your text</li>
        <li>Select an audio file</li>
        <li>Choose text style (Scroll, Bounce, or Static)</li>
        <li>Configure colors and font size</li>
        <li>Click OK</li>
        <li>Choose where to save the video</li>
        <li>Wait for the progress dialog to complete</li>
    </ol>

    <h2>Supported Media Formats</h2>
    <h3>Images</h3>
    <ul>
        <li>JPG/JPEG</li>
        <li>PNG</li>
        <li>BMP</li>
        <li>WEBP</li>
    </ul>

    <h3>Videos</h3>
    <ul>
        <li>MP4</li>
        <li>AVI</li>
        <li>MOV</li>
        <li>MKV</li>
        <li>WEBM</li>
        <li>FLV</li>
        <li>WMV</li>
        <li>M4V</li>
    </ul>

    <h3>Audio</h3>
    <ul>
        <li>MP3</li>
        <li>WAV</li>
    </ul>

    <h2>Settings</h2>
    <p>You can configure default settings in NVDA's settings dialog (NVDA+Ctrl+G) under "Video Maker":</p>
    <ul>
        <li><strong>Display mode:</strong> Blur, Fill, or Fit</li>
        <li><strong>Orientation:</strong> Landscape, Portrait, or Square</li>
        <li><strong>Size:</strong> SD, HD, or Full HD</li>
        <li><strong>Ken Burns effect:</strong> Enable/disable zoom effect</li>
        <li><strong>Transition:</strong> Choose transition type and duration</li>
        <li><strong>Caption:</strong> Position, text color, background color, font size</li>
        <li><strong>Quality:</strong> Low, Medium, or High</li>
        <li><strong>Watermark:</strong> Text and position</li>
        <li><strong>Background removal:</strong> Enable/disable</li>
        <li><strong>Background mode:</strong> Black, White, or Custom image</li>
        <li><strong>Running text style:</strong> Scroll, Bounce, or Static</li>
    </ul>

    <h2>Project Management</h2>
    <p>You can save and load projects to reuse your photo/video selections:</p>
    <ul>
        <li><strong>Save project:</strong> Saves the current media list with captions</li>
        <li><strong>Load project:</strong> Loads a previously saved project</li>
    </ul>
    <p>Projects are saved in <code>Documents\VideoMakerProjects</code> folder.</p>

    <h2>Progress Dialog</h2>
    <p>During video creation, a progress dialog appears with:</p>
    <ul>
        <li><strong>Progress bar:</strong> Shows completion percentage</li>
        <li><strong>Status text:</strong> Shows current operation</li>
        <li><strong>Pause button:</strong> Pause the process</li>
        <li><strong>Resume button:</strong> Resume the process</li>
        <li><strong>Cancel button:</strong> Cancel the process</li>
    </ul>

    <h2>Requirements</h2>
    <ul>
        <li>NVDA 2023.1 or later</li>
        <li>Windows 7 or later</li>
        <li>ffmpeg (included in add-on folder)</li>
    </ul>

    <h2>Known Issues</h2>
    <ul>
        <li>Long videos with many clips may take time to process</li>
        <li>Background removal works best with green/blue backgrounds</li>
        <li>Some video formats may require re-encoding, which takes longer</li>
    </ul>

    <h2>License</h2>
    <p>This add-on is licensed under GPL 2. See the license file for details.</p>

    <h2>Author</h2>
    <p>Kasturi Bhosale &lt;kasturibhosale.2207@gmail.com&gt;</p>

    <hr>
    <p><em>Version 1.0.0</em></p>
</body>
</html>