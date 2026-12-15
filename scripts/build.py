from pathlib import Path
import html, json, re, shlex, yaml
ROOT=Path(__file__).resolve().parents[1]
spec=yaml.safe_load((ROOT/'openapi.yaml').read_text())
esc=lambda value: html.escape(str(value),quote=True)
def rich(value):
    text=esc(value or '')
    tick=chr(96)
    return re.sub(tick+r'([^'+tick+r']+)'+tick,r'<code>\1</code>',text)
def block(value,label):
    return '<pre tabindex="0" role="region" aria-label="'+esc(label)+'"><code>'+esc(value)+'</code></pre>'
def schema_type(schema):
    if '$ref' in schema: return schema['$ref'].split('/')[-1]
    if schema.get('type')=='array': return 'array['+schema_type(schema.get('items',{}))+']'
    return schema.get('type') or ('oneOf' if 'oneOf' in schema else 'object')
def sample(schema,name):
    if name in ('api_key',): return '$FRIGATE_API_KEY'
    if schema.get('enum'): return str(schema['enum'][0])
    if name.endswith('_id') or name in ('id','site','country','operator','city','period','qty'): return '1'
    if schema.get('type')=='array': return '1001'
    if schema.get('type') in ('integer','number'): return str(schema.get('minimum',1))
    if schema.get('type')=='boolean': return 'true'
    if name=='ip_auth': return '192.0.2.10'
    return 'VALUE'
def params(op):
    result=list(op.get('parameters',[]))
    for content in op.get('requestBody',{}).get('content',{}).values():
        body=content.get('schema',{})
        for name,prop in body.get('properties',{}).items():
            result.append({'name':name,'in':'body','required':name in body.get('required',[]),'schema':prop,'description':prop.get('description','')})
    return result
def curl(path,method,op):
    data=['curl --get' if method=='get' else 'curl --request '+method.upper(),
          '  '+shlex.quote('https://frigate-proxy.com/ru/api'+path),
          '  --data-urlencode "api_key=$FRIGATE_API_KEY"']
    for p in params(op):
        if p.get('required'):
            name=p['name']
            if p.get('schema',{}).get('type')=='array' and not name.endswith('[]'): name+='[]'
            data.append('  --data-urlencode '+shlex.quote(name+'='+sample(p.get('schema',{}),p['name'])))
    return ' \\\n'.join(data)
def parameters_table(op):
    pp=[{'name':'api_key','in':'query / body','required':True,'schema':{'type':'string'},'description':'Ключ из личного кабинета.'}]+params(op)
    rows=[]
    for p in pp:
        schema=p.get('schema',{})
        text=p.get('description','')
        if 'enum' in schema: text+=' Допустимые значения: '+', '.join(map(str,schema['enum']))+'.'
        if 'default' in schema: text+=' По умолчанию: '+str(schema['default'])+'.'
        rows.append('<tr><th scope="row"><code>'+esc(p['name'])+'</code></th><td>'+esc(schema_type(schema))+'</td><td>'+('Да' if p.get('required') else 'Нет')+'</td><td>'+rich(text)+'</td></tr>')
    return '<div class="table-wrap" tabindex="0" role="region" aria-label="Параметры запроса"><table><caption>Параметры запроса</caption><thead><tr><th scope="col">Параметр</th><th scope="col">Тип</th><th scope="col">Обязателен</th><th scope="col">Описание</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'
groups={}
mutating={'/buy','/basket','/coupon','/pay','/prolong','/delete','/deposits','/orders_items','/ip_auth','/period_for_mobile_proxy','/set_fingerprint','/replace'}
for path,methods in spec['paths'].items():
    for method,op in methods.items():
        if method not in ('get','post','put','patch','delete','head','options'): continue
        groups.setdefault((op.get('tags') or ['Прочее'])[0],[]).append((path,method,op))
navigation=[]
sections=[]
count=0
for group,ops in groups.items():
    group_id='group-'+str(len(navigation))
    links=[]
    articles=[]
    for path,method,op in ops:
        count+=1
        anchor=method+'-'+path.strip('/').replace('/','-')
        links.append('<li><a href="#'+anchor+'" data-nav="'+anchor+'"><span class="method '+method+'">'+method.upper()+'</span> '+esc(path)+'</a></li>')
        warning='<p class="notice">Этот метод изменяет данные аккаунта или заказа. Пример выполняй только после проверки параметров.</p>' if path in mutating else ''
        responses=[]
        for status,response in op.get('responses',{}).items():
            for content_type,content in response.get('content',{}).items():
                schema=content.get('schema',{})
                responses.append('<details><summary>Ответ '+esc(status)+' · '+esc(content_type)+'</summary><p>'+rich(response.get('description',''))+'</p>'+block(json.dumps(schema,ensure_ascii=False,indent=2),'Схема ответа '+path)+'</details>')
        for name,response in op.get('responses',{}).items():
            for content in response.get('content',{}).values():
                for label,example in content.get('examples',{}).items():
                    if 'value' in example:
                        responses.append('<details><summary>Пример ответа: '+esc(label)+'</summary>'+block(json.dumps(example['value'],ensure_ascii=False,indent=2),'Пример ответа '+path)+'</details>')
        text=' '.join((path,op.get('summary',''),op.get('description',''),group)).lower()
        articles.append('<article class="endpoint" id="'+anchor+'" data-search="'+esc(text)+'"><p class="route"><span class="method '+method+'">'+method.upper()+'</span> <code>/ru/api'+esc(path)+'</code></p><h3>'+esc(op.get('summary',path))+'</h3><div class="description">'+rich(op.get('description',''))+'</div>'+warning+parameters_table(op)+'<h4>Пример cURL</h4>'+block(curl(path,method,op),'Пример cURL '+path)+'<button type="button" class="copy" data-copy aria-label="Копировать cURL для '+esc(path)+'" hidden>Копировать cURL</button>'+''.join(responses)+'</article>')
    navigation.append('<details open class="nav-group"><summary>'+esc(group)+'</summary><ul>'+''.join(links)+'</ul></details>')
    sections.append('<section class="api-group"><h2 id="'+group_id+'">'+esc(group)+'</h2>'+''.join(articles)+'</section>')
models=[]
for name,model in spec.get('components',{}).get('schemas',{}).items():
    models.append('<details id="schema-'+esc(name)+'"><summary>'+esc(name)+'</summary>'+block(json.dumps(model,ensure_ascii=False,indent=2),'Схема '+name)+'</details>')
page='''<!doctype html>
<html lang="ru"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Frigate Proxy — API мобильных и серверных прокси</title>
<meta name="description" content="Официальная документация Frigate Proxy (frigate-proxy): API мобильных и серверных прокси, каталог, заказы, продление и замена локации. Примеры cURL и OpenAPI.">
<link rel="canonical" href="https://frigate-proxy.github.io/">
<meta property="og:type" content="website"><meta property="og:title" content="Frigate Proxy API">
<meta property="og:url" content="https://frigate-proxy.github.io/"><meta property="og:description" content="Официальная документация Frigate Proxy: методы API, параметры и примеры интеграции."><meta name="twitter:card" content="summary">
<meta name="referrer" content="strict-origin-when-cross-origin">
<link rel="stylesheet" href="assets/style.css"><script defer src="assets/app.js"></script>
<script type="application/ld+json">{"@context": "https://schema.org", "@type": "TechArticle", "headline": "Frigate Proxy API — документация мобильных и серверных прокси", "inLanguage": "ru", "url": "https://frigate-proxy.github.io/", "mainEntityOfPage": "https://frigate-proxy.github.io/", "author": {"@type": "Organization", "name": "Frigate Proxy", "url": "https://frigate-proxy.com/", "sameAs": ["https://github.com/frigate-proxy"]}}</script>
</head><body>
<a class="skip" href="#overview">Перейти к документации</a>
<header><a class="brand" href="https://frigate-proxy.com/">Frigate Proxy</a><span>Документация API</span>
<nav aria-label="Основная"><a href="openapi.yaml" download>OpenAPI YAML</a><a href="https://frigate-proxy.com/ru/develops">Получить API-ключ</a></nav></header>
<div class="layout"><aside>
<search hidden id="search-panel"><label for="method-search">Найти метод</label><input id="method-search" type="search" placeholder="Например, balance" aria-controls="reference"><p id="search-status" role="status"></p></search>
<nav aria-label="Методы API"><a class="overview-link" href="#overview">Начало работы</a>'''+''.join(navigation)+'''<a class="overview-link" href="#models">Схемы данных</a></nav>
</aside><main id="reference">
<h1 id="overview" tabindex="-1">Frigate Proxy API</h1>
<p class="intro">API мобильных и серверных прокси для интеграции с твоими приложениями.</p>
<p>'''+str(count)+''' методов. Формат ответов — JSON. Базовый адрес:</p>
'''+block('https://frigate-proxy.com/ru/api/','Базовый адрес API')+'''
<p>Также поддерживается языковой сегмент <code>/en/api/</code>.</p>
<section><h2>Первый запрос</h2>
<p>Получи ключ в <a href="https://frigate-proxy.com/ru/develops">личном кабинете</a> и сохрани его в переменную окружения <code>FRIGATE_API_KEY</code>. Пример чтения баланса:</p>
'''+block('curl --get \\\n  https://frigate-proxy.com/ru/api/balance \\\n  --data-urlencode "api_key=$FRIGATE_API_KEY"','Первый запрос к API')+'''
<p>Если для ключа включён список разрешённых IP, отправляй запрос с одного из этих адресов. Ключ используется на стороне твоего приложения и не нужен для просмотра документации.</p>
</section>
<section><h2>Ответы и ограничения</h2>
<p>У большинства методов успех обозначается <code>code: 0</code>, ошибка — <code>code: 1</code>. Текст ошибки может находиться в <code>msg</code> или <code>message</code>. Исключения описаны у соответствующего метода.</p>
<p>Общий лимит — 120 запросов в минуту на ключ. При ответе HTTP <code>429</code> учитывай заголовок <code>Retry-After</code> и повтори запрос после указанной задержки.</p>
<p>Некоторые исторические методы изменяют данные через GET. Перед их вызовом проверяй параметры; автоматический повтор оплаты или замены может быть нежелателен.</p>
</section>
<p id="no-results" hidden>Методы не найдены. Попробуй другое название или очисти поиск.</p>
'''+''.join(sections)+'''
<section id="models"><h2>Схемы данных</h2><p>Ссылки <code>#/components/schemas/…</code> в ответах указывают на схемы ниже. Полную спецификацию можно импортировать в Postman или другой OpenAPI-клиент.</p>'''+''.join(models)+'''</section>
</main></div>
<footer>Frigate Proxy API · <a href="https://github.com/frigate-proxy/frigate-proxy.github.io">Исходники документации</a></footer>
</body></html>'''
(ROOT/'index.html').write_text(page)
print('Built',count,'operations and',len(models),'schemas.')
