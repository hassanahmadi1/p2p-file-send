from flask import Flask, request, send_from_directory, render_template_string, jsonify
import os
import socket
import qrcode
from datetime import datetime
from waitress import serve

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip

local_ip = get_local_ip()
PORT = 5000
URL = f"http://{local_ip}:{PORT}"

# QR code
qr = qrcode.make(URL)
qr.save("qr.png")

def get_file_info(filename):
    path = os.path.join(UPLOAD_FOLDER, filename)
    size = os.path.getsize(path)
    ext = os.path.splitext(filename)[1]
    mtime = datetime.fromtimestamp(os.path.getmtime(path)).strftime('%Y-%m-%d %H:%M:%S')
    return {"name": filename, "size": size, "ext": ext, "time": mtime}

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Local P2P File Transfer</title>
<style>
:root {
    --desktop-bg: linear-gradient(135deg,#1e3c72,#2a5298);
    --mobile-bg: linear-gradient(135deg,#ff512f,#dd2476);
    --file-bg: rgba(255,255,255,0.1);
    --file-hover: rgba(255,255,255,0.2);
    --btn-color: #00ffcc;
    --btn-hover: #00c6ff;
}
body{
    font-family: Arial, sans-serif;
    margin:0; padding:0;
    min-height:100vh;
    display:flex;
    justify-content:center;
    align-items:flex-start;
    padding-top:30px;
    background: var(--desktop-bg);
    transition: background 0.5s;
}
.container{
    width: 90%;
    max-width: 550px;
    background: var(--file-bg);
    padding: 25px;
    border-radius: 15px;
    box-shadow: 0 8px 25px rgba(0,0,0,0.5);
    color:white;
}
h2,h3{text-align:center;}
input[type=file]{display:block;margin:10px auto;}
button{padding:10px 20px;border:none;border-radius:8px;background: var(--btn-color);color:black;cursor:pointer;transition: background 0.3s;margin-top:10px;}
button:hover{background: var(--btn-hover);}
.file-list{margin-top:20px;}
.file-item{display:flex;justify-content: space-between;align-items:center;background: var(--file-bg);padding:10px;margin-bottom:10px;border-radius:8px;transition: background 0.3s, transform 0.3s;}
.file-item.new{animation: pop 0.5s ease-out;}
@keyframes pop{0%{transform: scale(0.5); opacity:0;}100%{transform: scale(1); opacity:1;}}
.file-item:hover{background: var(--file-hover);}
.file-name{word-break: break-all;}
.download-btn{text-decoration:none;background: var(--btn-color);color:black;padding:5px 10px;border-radius:6px;transition: background 0.3s;}
.download-btn:hover{background: var(--btn-hover);}
.progress-container{width:100%;background: rgba(255,255,255,0.2);border-radius: 6px;margin-top:5px;height:10px;}
.progress-bar{height:10px;background:#00ffcc;width:0%;border-radius:6px;transition: width 0.3s;}

/* Popup */
.popup{
    position: fixed;
    top:50%; left:50%;
    transform: translate(-50%,-50%);
    background: #141414;
    color:white;
    padding:20px;
    border-radius:10px;
    box-shadow:0 5px 15px rgba(0,0,0,0.7);
    z-index:1000;
    display:none;
}
.popup h3{margin-top:0;}
.popup button{margin-top:10px;}

/* Responsive for mobile */
@media (max-width:600px){
    body{background: var(--mobile-bg);}
    .container{padding:20px;}
}
</style>
</head>
<body>
<div class="container">
<h2>🚀 Local P2P File Transfer</h2>
<p>Scan QR Code to connect:</p>
<img src="/qr" width="180" style="display:block;margin:0 auto 20px auto;">

<h3>Upload from Mobile:</h3>
<form id="uploadForm">
<input type="file" name="file" id="fileInput">
<button type="submit">Upload to PC</button>
<div class="progress-container"><div class="progress-bar" id="progressBar"></div></div>
</form>

<h3>Files on PC:</h3>
<div class="file-list" id="fileList"></div>
</div>

<div class="popup" id="downloadPopup">
<h3>Downloading File</h3>
<p id="popupInfo"></p>
<div class="progress-container"><div class="progress-bar" id="popupProgress"></div></div>
<button onclick="closePopup()">Close</button>
</div>

<script>
// Notification صوتی و ویبره
let audio = new Audio('data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YQAAAAA=');
function notifyNewFile(){ 
    if(Notification.permission==='granted'){
        new Notification('File Added','body: New file uploaded!');
    }
    audio.play();
    if(navigator.vibrate){ navigator.vibrate(300);}
}

// Fetch فایل‌ها هر 2 ثانیه
let knownFiles = [];
function fetchFiles(){
    fetch('/list_files')
    .then(r=>r.json())
    .then(data=>{
        const fileList = document.getElementById('fileList');
        data.files.forEach(f=>{
            if(!knownFiles.includes(f)){
                knownFiles.push(f);
                const div = document.createElement('div');
                div.className='file-item new';
                div.dataset.name=f;
                div.innerHTML = `<span class="file-name">${f}</span> <button class="download-btn" onclick="downloadFile('${f}')">Download</button>`;
                fileList.prepend(div);
                notifyNewFile();
            }
        });
    });
}
setInterval(fetchFiles,2000);

// آپلود با progress bar
document.getElementById('uploadForm').addEventListener('submit',function(e){
    e.preventDefault();
    const fileInput=document.getElementById('fileInput');
    const file=fileInput.files[0];
    if(!file) return;
    const formData=new FormData();
    formData.append('file',file);
    const xhr=new XMLHttpRequest();
    xhr.open('POST','/',true);
    xhr.upload.onprogress=function(e){
        if(e.lengthComputable){
            const percent=(e.loaded/e.total)*100;
            document.getElementById('progressBar').style.width=percent+'%';
        }
    }
    xhr.onload=function(){
        document.getElementById('progressBar').style.width='0%';
        fileInput.value='';
        fetchFiles();
    }
    xhr.send(formData);
});

// دانلود با popup و progress bar
function downloadFile(filename){
    const popup = document.getElementById('downloadPopup');
    const progress = document.getElementById('popupProgress');
    const info = document.getElementById('popupInfo');

    // مشخصات فایل
    fetch('/file_info/'+filename)
    .then(r=>r.json())
    .then(data=>{
        info.innerHTML=`Name: ${data.name}<br>Format: ${data.ext}<br>Size: ${data.size} bytes<br>Modified: ${data.time}`;
        popup.style.display='block';

        // دانلود با XMLHttpRequest
        const xhr = new XMLHttpRequest();
        xhr.open('GET','/download/'+filename,true);
        xhr.responseType='blob';
        xhr.onprogress=function(e){
            if(e.lengthComputable){
                const percent = (e.loaded/e.total)*100;
                progress.style.width=percent+'%';
            }
        }
        xhr.onload=function(){
            progress.style.width='100%';
            const url = window.URL.createObjectURL(xhr.response);
            const a = document.createElement('a');
            a.href=url;
            a.download=data.name;
            document.body.appendChild(a);
            a.click();
            a.remove();
        }
        xhr.send();
    });
}

function closePopup(){
    document.getElementById('downloadPopup').style.display='none';
    document.getElementById('popupProgress').style.width='0%';
}

// درخواست اجازه Notification
if(Notification.permission!=='granted'){ Notification.requestPermission();}
</script>
</body>
</html>
"""

@app.route("/", methods=["GET","POST"])
def home():
    if request.method=="POST":
        file=request.files.get('file')
        if file:
            file.save(os.path.join(UPLOAD_FOLDER,file.filename))
    return render_template_string(HTML)

@app.route("/list_files")
def list_files():
    files = os.listdir(UPLOAD_FOLDER)
    return jsonify({"files":files})

@app.route("/file_info/<filename>")
def file_info(filename):
    return jsonify(get_file_info(filename))

@app.route("/download/<filename>")
def download(filename):
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)

@app.route("/qr")
def qr_route():
    return send_from_directory(".", "qr.png")

if __name__=="__main__":
    print(f"Server running at {URL} - Scan QR to connect")
    serve(app, host="0.0.0.0", port=PORT)

