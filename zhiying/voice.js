/* 智影 AI · 统一朗读：本机语音 + 网络语音三路兜底（任一失败自动换下一路） */
(function(){
  var netBusy = false;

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

  function sayLocal(text, onFail){
    try{
      if(!window.speechSynthesis || !window.SpeechSynthesisUtterance){ onFail(); return }
      speechSynthesis.cancel();
      setTimeout(function(){
        try{
          var u = new SpeechSynthesisUtterance(text);
          u.lang = 'zh-CN'; u.rate = 1; u.pitch = 1; u.volume = 1;
          var v = zhVoice(); if(v) u.voice = v;
          var started = false;
          u.onstart = function(){ started = true };
          speechSynthesis.speak(u);
          setTimeout(function(){
            try{ if(!started && !speechSynthesis.speaking) onFail(); }catch(e){ onFail() }
          }, 1100);
        }catch(e){ onFail() }
      }, 130);
    }catch(e){ onFail() }
  }

  function srcs(t){
    return [
      'https://tts.baidu.com/text2audio?cuid=baike&lan=zh&ctp=1&pdt=301&vol=9&rate=32&per=0&tex=' + t,
      'https://dict.youdao.com/dictvoice?le=zh&type=2&audio=' + t,
      'https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl=zh-CN&q=' + t
    ];
  }

  function sayNet(text, onFail){
    var chunks = [];
    for(var i=0;i<text.length;i+=140) chunks.push(text.slice(i,i+140));
    var idx = 0, cur = null;
    netBusy = true;
    function next(){
      if(idx >= chunks.length){ netBusy = false; return }
      var list = srcs(encodeURIComponent(chunks[idx])), si = 0;
      (function trySrc(){
        if(si >= list.length){ netBusy = false; if(onFail) onFail(); return }
        var a = new Audio(list[si++]);
        cur = a;
        a.onended = function(){ idx++; next() };
        a.onerror = function(){ trySrc() };
        var p = a.play();
        if(p && p.catch) p.catch(function(){ trySrc() });
      })();
    }
    next();
  }

  window.zySay = function(text){
    if(!text) return;
    var used = false;
    sayLocal(text, function(){ if(used) return; used = true; sayNet(text) });
  };
  window.zySayStop = function(){
    try{ speechSynthesis.cancel() }catch(e){}
    netBusy = false;
  };
  window.zySayNetOnly = function(text){ sayNet(text) };
  window.zyVoiceReady = function(){
    try{ return !!(window.speechSynthesis && speechSynthesis.getVoices().length) }catch(e){ return false }
  };
  try{
    if(window.speechSynthesis) speechSynthesis.onvoiceschanged = function(){};
  }catch(e){}
})();
