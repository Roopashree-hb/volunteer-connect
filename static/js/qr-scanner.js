document.addEventListener('DOMContentLoaded',()=>{
 const video=document.getElementById('qrVideo'),canvas=document.getElementById('qrCanvas'),msg=document.getElementById('qrMessage'),input=document.getElementById('scanToken');
 if(!video)return;
 let stream=null,run=false,busy=false; const ctx=canvas.getContext('2d',{willReadFrequently:true});
 let detector=null;try{if('BarcodeDetector' in window)detector=new BarcodeDetector({formats:['qr_code']});}catch(e){}
 function stop(){run=false;if(stream)stream.getTracks().forEach(t=>t.stop());stream=null;video.classList.add('d-none');}
 async function decode(source,w,h){if(!w||!h)return null;canvas.width=w;canvas.height=h;ctx.drawImage(source,0,0,w,h);if(detector){try{const codes=await detector.detect(canvas);if(codes.length)return codes[0].rawValue;}catch(e){}}if(window.jsQR){const img=ctx.getImageData(0,0,w,h);const result=window.jsQR(img.data,w,h);return result?.data||null;}return null;}
 function found(value){if(!value)return;input.value=value;msg.textContent='Code captured. Click Record attendance to confirm.';stop();}
 async function frame(){if(!run)return;if(!busy&&video.readyState>=2){busy=true;try{const result=await decode(video,video.videoWidth,video.videoHeight);if(result)found(result);}catch(e){msg.textContent='Camera scan failed; try an image or paste the code.';stop();}finally{busy=false;}}if(run)requestAnimationFrame(frame);}
 document.getElementById('startScanner').addEventListener('click',async()=>{try{if(!detector&&!window.jsQR)throw Error('Scanner unavailable. Paste the manual code or use a supported browser with internet.');if(!navigator.mediaDevices?.getUserMedia)throw Error('Camera requires localhost or HTTPS. Paste the manual code instead.');stop();stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false});video.srcObject=stream;video.classList.remove('d-none');await video.play();run=true;msg.textContent='Point the camera at the QR code.';frame();}catch(e){msg.textContent=e.message;stop();}});
 document.getElementById('stopScanner').addEventListener('click',stop);
 document.getElementById('qrImage').addEventListener('change',async e=>{const f=e.target.files[0];if(!f)return;const url=URL.createObjectURL(f);try{const img=new Image();img.src=url;await img.decode();const result=await decode(img,img.width,img.height);if(result)found(result);else msg.textContent='No readable code found. Paste the manual code instead.';}catch(e){msg.textContent='Could not read the image.';}finally{URL.revokeObjectURL(url);}});
 window.addEventListener('pagehide',stop);
});
