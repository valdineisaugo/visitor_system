/**
 * Webcam capture module for visitor registration.
 * Requires elements: #webcam-toggle, #webcam-section, #webcam-video,
 * #webcam-canvas, #webcam-preview, #webcam-status,
 * #btn-start-cam, #btn-capture, #btn-retake, #photo-data, #photo-thumb
 */
(function () {
  'use strict';

  const toggle     = document.getElementById('webcam-toggle');
  const section    = document.getElementById('webcam-section');
  const video      = document.getElementById('webcam-video');
  const canvas     = document.getElementById('webcam-canvas');
  const preview    = document.getElementById('webcam-preview');
  const statusEl   = document.getElementById('webcam-status');
  const btnStart   = document.getElementById('btn-start-cam');
  const btnCapture = document.getElementById('btn-capture');
  const btnRetake  = document.getElementById('btn-retake');
  const photoInput = document.getElementById('photo-data');
  const photoThumb = document.getElementById('photo-thumb');
  const thumbWrap  = document.getElementById('photo-thumb-wrap');

  let stream = null;

  if (!toggle || !section) return;

  /* ── Persist webcam toggle via API ───────────────────────────── */
  toggle.addEventListener('change', async () => {
    section.style.display = toggle.checked ? '' : 'none';
    if (!toggle.checked) stopStream();

    try {
      await fetch('/api/settings/webcam', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ enabled: toggle.checked })
      });
    } catch (_) {}
  });

  /* ── Start camera ─────────────────────────────────────────────── */
  btnStart && btnStart.addEventListener('click', startCamera);

  async function startCamera() {
    setStatus('Solicitando acesso à câmera...', '');
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user' }, audio: false });
      video.srcObject = stream;
      video.style.display = '';
      preview.style.display = 'none';
      btnStart.style.display = 'none';
      btnCapture.style.display = '';
      btnRetake.style.display = 'none';
      setStatus('Câmera pronta. Posicione o visitante e capture.', 'ready');
    } catch (err) {
      const msg = err.name === 'NotAllowedError'
        ? 'Permissão negada. Autorize o acesso à câmera no navegador.'
        : `Erro ao acessar câmera: ${err.message}`;
      setStatus(msg, 'error');
    }
  }

  /* ── Capture frame ────────────────────────────────────────────── */
  btnCapture && btnCapture.addEventListener('click', () => {
    if (!stream) return;
    canvas.width  = video.videoWidth  || 640;
    canvas.height = video.videoHeight || 480;
    canvas.getContext('2d').drawImage(video, 0, 0);

    const dataUrl = canvas.toDataURL('image/jpeg', 0.85);
    photoInput.value = dataUrl;

    preview.src = dataUrl;
    preview.style.display = '';
    video.style.display = 'none';
    btnCapture.style.display = 'none';
    btnRetake.style.display = '';

    if (photoThumb && thumbWrap) {
      photoThumb.src = dataUrl;
      thumbWrap.style.display = '';
    }

    stopStream();
    setStatus('Foto capturada com sucesso!', 'ready');
  });

  /* ── Retake ───────────────────────────────────────────────────── */
  btnRetake && btnRetake.addEventListener('click', () => {
    photoInput.value = '';
    preview.style.display = 'none';
    if (thumbWrap) thumbWrap.style.display = 'none';
    btnStart.style.display = '';
    btnRetake.style.display = 'none';
    setStatus('', '');
    startCamera();
  });

  /* ── Helpers ──────────────────────────────────────────────────── */
  function stopStream() {
    if (stream) {
      stream.getTracks().forEach(t => t.stop());
      stream = null;
    }
  }

  function setStatus(msg, cls) {
    if (!statusEl) return;
    statusEl.textContent = msg;
    statusEl.className = 'webcam-status' + (cls ? ' ' + cls : '');
  }

  /* Stop stream when leaving page */
  window.addEventListener('beforeunload', stopStream);
  window.addEventListener('pagehide', stopStream);

  /* ── Update photo on visitor view page ───────────────────────── */
  const updateBtn = document.getElementById('btn-update-photo');
  if (updateBtn) {
    updateBtn.addEventListener('click', async () => {
      if (!photoInput.value) {
        alert('Capture uma foto primeiro.');
        return;
      }
      const visitorId = updateBtn.dataset.visitorId;
      try {
        const res = await fetch(`/visitors/${visitorId}/photo`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ photo_data: photoInput.value })
        });
        const data = await res.json();
        if (data.success) {
          document.querySelectorAll('.profile-photo').forEach(img => { img.src = data.photo_url; });
          alert('Foto atualizada com sucesso!');
        } else {
          alert('Erro ao salvar foto: ' + data.error);
        }
      } catch (err) {
        alert('Erro de comunicação: ' + err.message);
      }
    });
  }
})();
