'use strict';
const searchPanel=document.getElementById('search-panel');
const searchInput=document.getElementById('method-search');
const searchStatus=document.getElementById('search-status');
const endpoints=Array.from(document.querySelectorAll('.endpoint'));
const navigation=Array.from(document.querySelectorAll('[data-nav]'));
let announceTimer;
searchPanel.hidden=false;
searchInput.addEventListener('input',()=>{
  const query=searchInput.value.trim().toLocaleLowerCase('ru');
  const visible=new Set();
  endpoints.forEach(endpoint=>{
    endpoint.hidden=!endpoint.dataset.search.includes(query);
    if(!endpoint.hidden)visible.add(endpoint.id);
  });
  navigation.forEach(link=>{link.parentElement.hidden=!visible.has(link.dataset.nav);});
  document.querySelectorAll('.api-group').forEach(group=>{
    group.hidden=!Array.from(group.querySelectorAll('.endpoint')).some(endpoint=>!endpoint.hidden);
  });
  document.querySelectorAll('.nav-group').forEach(group=>{
    group.hidden=!Array.from(group.querySelectorAll('li')).some(item=>!item.hidden);
  });
  document.getElementById('no-results').hidden=visible.size!==0;
  clearTimeout(announceTimer);
  announceTimer=setTimeout(()=>{searchStatus.textContent='Методов найдено: '+visible.size;},300);
});
if(navigator.clipboard && window.isSecureContext){
  document.querySelectorAll('[data-copy]').forEach(button=>{
    button.hidden=false;
    button.addEventListener('click',async()=>{
      try{
        await navigator.clipboard.writeText(button.previousElementSibling.textContent);
        searchStatus.textContent='Пример cURL скопирован.';
      }catch{
        const pre=button.previousElementSibling;
        pre.focus();
        const range=document.createRange();
        range.selectNodeContents(pre);
        const selection=window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        searchStatus.textContent='Пример выделен. Скопируй его сочетанием клавиш.';
      }
    });
  });
}
