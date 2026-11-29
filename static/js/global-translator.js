(function(){
  'use strict';
  function start(){
    var widgets=document.querySelectorAll('[data-ys-translator]');
    widgets.forEach(function(widget,index){if(index>0)widget.remove();});
    var root=widgets[0];
    if(!root||root.dataset.initialised==='true')return;
    root.dataset.initialised='true';
    var headerTarget=document.querySelector('.top-bar .top-right')||document.querySelector('.ys-global-header')||document.querySelector('.navbar .container')||document.querySelector('header');
    if(headerTarget){headerTarget.appendChild(root);root.classList.add('ys-translator--embedded');}
    var toggle=root.querySelector('.ys-translator-toggle');
    var panel=root.querySelector('.ys-translator-panel');
    var close=root.querySelector('[data-ys-translator-close]');
    var original=root.querySelector('[data-ys-translator-original]');
    var status=root.querySelector('[data-ys-translator-status]');
    var picker=root.querySelector('[data-ys-language-picker]');
    var search=root.querySelector('[data-ys-language-search]');
    var languageList=root.querySelector('[data-ys-language-list]');
    var empty=root.querySelector('[data-ys-language-empty]');
    var providerLoaded=false;
    var languageButtons=[];
    function filterLanguages(){
      var query=search.value.trim().toLocaleLowerCase();
      var visible=0;
      languageButtons.forEach(function(button){
        var matches=!query||button.textContent.toLocaleLowerCase().indexOf(query)!==-1;
        button.hidden=!matches;
        if(matches)visible+=1;
      });
      empty.hidden=visible!==0;
    }
    function buildLanguagePicker(combo){
      if(languageButtons.length)return;
      var languages=Array.prototype.slice.call(combo.options).filter(function(option){return option.value;}).map(function(option){
        return {label:option.textContent.trim(),value:option.value};
      }).sort(function(a,b){return a.label.localeCompare(b.label,undefined,{sensitivity:'base'});});
      languages.forEach(function(language){
        var button=document.createElement('button');
        button.type='button';
        button.className='ys-language-option';
        button.setAttribute('role','option');
        button.setAttribute('aria-selected',String(combo.value===language.value));
        button.dataset.value=language.value;
        button.textContent=language.label;
        button.addEventListener('click',function(){
          languageButtons.forEach(function(item){item.setAttribute('aria-selected','false');});
          button.setAttribute('aria-selected','true');
          combo.value=language.value;
          status.textContent='Translating this page to '+language.label+'…';
          combo.dispatchEvent(new Event('change'));
        });
        languageList.appendChild(button);
        languageButtons.push(button);
      });
      picker.hidden=false;
      status.textContent='Search or choose a language to translate this entire page.';
      if(!panel.hidden)search.focus();
    }
    function waitForLanguages(){
      var attempts=0;
      var timer=window.setInterval(function(){
        var combo=document.querySelector('select.goog-te-combo');
        attempts+=1;
        if(combo&&combo.options.length>1){window.clearInterval(timer);buildLanguagePicker(combo);}
        else if(attempts>=50){window.clearInterval(timer);status.textContent='Language choices are taking longer than expected to load.';}
      },100);
    }
    function providerReady(){
      if(providerLoaded||!window.google||!google.translate||!google.translate.TranslateElement)return;
      providerLoaded=true;
      new google.translate.TranslateElement({pageLanguage:'en',autoDisplay:false,layout:google.translate.TranslateElement.InlineLayout.HORIZONTAL},'google_translate_element');
      waitForLanguages();
    }
    window.googleTranslateElementInit=providerReady;
    function loadProvider(){
      if(window.google&&google.translate&&google.translate.TranslateElement){providerReady();return;}
      if(document.getElementById('ys-google-translate-script'))return;
      status.textContent='Loading available languages…';
      var script=document.createElement('script');
      script.id='ys-google-translate-script';
      script.src='https://translate.google.com/translate_a/element.js?cb=googleTranslateElementInit';
      script.async=true;
      script.onerror=function(){status.textContent='The translation service could not load. Check the internet connection and try again.';};
      document.head.appendChild(script);
    }
    function setOpen(open){panel.hidden=!open;toggle.setAttribute('aria-expanded',String(open));if(open){loadProvider();if(languageButtons.length)search.focus();}else toggle.focus();}
    toggle.addEventListener('click',function(){setOpen(panel.hidden);});
    close.addEventListener('click',function(){setOpen(false);});
    original.addEventListener('click',function(){
      var expires='Thu, 01 Jan 1970 00:00:00 GMT';
      document.cookie='googtrans=; expires='+expires+'; path=/';
      document.cookie='googtrans=; expires='+expires+'; path=/; domain='+location.hostname;
      location.reload();
    });
    search.addEventListener('input',filterLanguages);
    search.addEventListener('keydown',function(event){
      if(event.key!=='ArrowDown')return;
      var first=languageButtons.find(function(button){return !button.hidden;});
      if(first){event.preventDefault();first.focus();}
    });
    languageList.addEventListener('keydown',function(event){
      if(event.key!=='ArrowDown'&&event.key!=='ArrowUp')return;
      var visible=languageButtons.filter(function(button){return !button.hidden;});
      var index=visible.indexOf(document.activeElement);
      if(index===-1)return;
      event.preventDefault();
      visible[(index+(event.key==='ArrowDown'?1:-1)+visible.length)%visible.length].focus();
    });
    document.addEventListener('keydown',function(event){if(event.key==='Escape'&&!panel.hidden)setOpen(false);});
    document.addEventListener('click',function(event){if(!panel.hidden&&!root.contains(event.target))setOpen(false);});
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start);else start();
}());
