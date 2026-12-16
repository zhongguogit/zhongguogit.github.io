/* 智影 AI · 统一朗读：本机语音 + 网络语音三路兜底（任一失败自动换下一路） */
(function(){
  var seq = 0;
  var localTimer = null, failTimer = null;
  var localSpeaking = false, netPlaying = false;
  var audio = null;
  var pending = null;

  function emit(state, kind, opts){
    var detail = {state: state, kind: kind || ''};
    try{ window.dispatchEvent(new CustomEvent('zyvoice', {detail: detail})); }catch(e){}
    if(!opts) return;
    var fn = state === 'start' ? opts.onstart : state === 'end' ? opts.onend :
             state === 'blocked' ? opts.onblocked : state === 'fail' ? opts.onfail : null;
    if(fn){ try{ fn(detail) }catch(e){} }
  }
  function clearTimers(){
    if(localTimer){ clearTimeout(localTimer); localTimer = null; }
    if(failTimer){ clearTimeout(failTimer); failTimer = null; }
  }
  function stopAudio(){
    netPlaying = false;
    if(audio){
      try{ audio.onended = null; audio.onerror = null; audio.pause(); }catch(e){}
    }
  }
  function stopAll(){
    seq++;
    clearTimers();
    localSpeaking = false;
    stopAudio();
    pending = null;
    try{ if(window.speechSynthesis) speechSynthesis.cancel(); }catch(e){}
  }

  function zhVoice(){
    try{
      var vs = speechSynthesis.getVoices() || [];
      for(var i=0;i<vs.length;i++){
        var v = vs[i];
        if(/^(zh|cmn)/i.test(v.lang||'') || /Chinese|中文|普通话|Mandarin/i.test(v.name||'')) return v;
      }
      return vs[0] || null;
    }catch(e){ return null }
  }

  function sayLocal(text, token, opts, onFail){
    if(!window.speechSynthesis || !window.SpeechSynthesisUtterance) return false;
    var failed = false;
    function fail(){
      if(failed || token !== seq) return;
      failed = true;
      localSpeaking = false;
      if(failTimer){ clearTimeout(failTimer); failTimer = null; }
      onFail();
    }
    function begin(){
      localTimer = null;
      if(token !== seq) return;
      try{
        var u = new SpeechSynthesisUtterance(text);
        u.lang = 'zh-CN'; u.rate = 1; u.pitch = 1; u.volume = 1;
        var v = zhVoice(); if(v) u.voice = v;
        var started = false;
        u.onstart = function(){
          if(token !== seq) return;
          started = true; localSpeaking = true;
          if(failTimer){ clearTimeout(failTimer); failTimer = null; }
          emit('start', 'local', opts);
        };
        u.onend = function(){
          if(token !== seq) return;
          localSpeaking = false;
          emit('end', 'local', opts);
        };
        u.onerror = function(){
          if(token !== seq) return;
          if(started){ localSpeaking = false; emit('end', 'local', opts); return; }
          fail();
        };
        speechSynthesis.speak(u);
        if(!started){
          failTimer = setTimeout(function(){
            if(token !== seq || started) return;
            try{ if(!speechSynthesis.speaking) fail(); }catch(e){ fail(); }
          }, 1000);
        }
      }catch(e){ fail(); }
    }
    try{
      var active = false;
      try{ active = !!(speechSynthesis.speaking || speechSynthesis.pending); }catch(e){}
      try{ speechSynthesis.cancel(); }catch(e){}
      if(active) localTimer = setTimeout(begin, 80);
      else begin();
      return true;
    }catch(e){ return false; }
  }

  function srcs(t){
    return [
      'https://tts.baidu.com/text2audio?cuid=baike&lan=zh&ctp=1&pdt=301&vol=9&rate=32&per=0&tex=' + t,
      'https://dict.youdao.com/dictvoice?le=zh&type=2&audio=' + t,
      'https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl=zh-CN&q=' + t
    ];
  }

  function sayNet(text, token, opts){
    var chunks = [];
    for(var i=0;i<text.length;i+=140) chunks.push(text.slice(i,i+140));
    var idx = 0, attempt = 0;
    netPlaying = true;
    function finishBlocked(){
      if(token !== seq) return;
      netPlaying = false;
      pending = {text: text, opts: opts};
      emit('blocked', 'net', opts);
    }
    function finish(){
      if(token !== seq) return;
      netPlaying = false;
      emit('end', 'net', opts);
    }
    function playChunk(){
      if(token !== seq) return;
      if(idx >= chunks.length){ finish(); return; }
      var list = srcs(encodeURIComponent(chunks[idx])), si = 0;
      function trySrc(){
        if(token !== seq) return;
        if(si >= list.length){ finishBlocked(); return; }
        var myAttempt = ++attempt;
        var url = list[si++];
        try{
          if(!audio) audio = new Audio();
          audio.onended = function(){
            if(token !== seq || myAttempt !== attempt) return;
            idx++; playChunk();
          };
          audio.onerror = function(){
            if(token !== seq || myAttempt !== attempt) return;
            trySrc();
          };
          audio.src = url;
          var started = false;
          function onStart(){
            if(token !== seq || myAttempt !== attempt) return;
            if(!started){ started = true; emit('start', 'net', opts); }
          }
          var pr = audio.play();
          if(pr && pr.then){
            pr.then(onStart, function(err){
              if(token !== seq || myAttempt !== attempt) return;
              var blocked = err && (err.name === 'NotAllowedError' || err.name === 'SecurityError' ||
                /gesture|interact|not allowed/i.test(err.message || ''));
              if(blocked){ finishBlocked(); return; }
              trySrc();
            });
          } else onStart();
        }catch(e){ trySrc(); }
      }
      trySrc();
    }
    playChunk();
  }

  window.zySay = function(text, opts){
    if(!text) return;
    stopAll();
    var token = seq;
    var str = String(text);
    function fallback(){
      if(token !== seq) return;
      if(failTimer){ clearTimeout(failTimer); failTimer = null; }
      try{ if(window.speechSynthesis) speechSynthesis.cancel(); }catch(e){}
      sayNet(str, token, opts);
    }
    if(!sayLocal(str, token, opts, fallback)) fallback();
  };
  window.zySayStop = function(){
    stopAll();
    emit('stop', '', null);
  };
  window.zySayNetOnly = function(text, opts){
    if(!text) return;
    stopAll();
    sayNet(String(text), seq, opts);
  };
  window.zyVoiceBusy = function(){ return !!(localSpeaking || netPlaying); };
  window.zyVoicePending = function(){ return !!pending; };
  window.zyVoiceRetry = function(){
    if(!pending || localSpeaking || netPlaying) return false;
    var p = pending; pending = null;
    try{ if(window.speechSynthesis) speechSynthesis.cancel(); }catch(e){}
    sayNet(p.text, seq, p.opts);
    return true;
  };
  window.zyVoiceReady = function(){
    try{ return !!(window.speechSynthesis && speechSynthesis.getVoices().length) }catch(e){ return false }
  };
  try{
    if(window.speechSynthesis) speechSynthesis.onvoiceschanged = function(){};
  }catch(e){}

  function onGesture(e){
    if(!pending) return;
    var t = e && e.target;
    if(t && t.closest && (t.closest('#voice') || t.closest('#snd'))) return;
    window.zyVoiceRetry();
  }
  try{
    ['pointerdown','touchstart','keydown','click'].forEach(function(ev){
      document.addEventListener(ev, onGesture, {capture:true, passive:true});
    });
  }catch(e){
    try{ document.addEventListener('click', onGesture, true); }catch(_e){}
  }
})();
