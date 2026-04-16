import re

with open('app/services/grafana_assets.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Just convert it to a docstring by taking the `content` blocks out
text = text.replace('"<div', '"""<div').replace('</div>"', '</div>"""')
text = text.replace('"<style>', '"""<style>').replace('{{/with}}"', '{{/with}}"""')
text = text.replace('"{{#if', '"""{{#if').replace('{{/if}}"', '{{/if}}"""')

with open('app/services/grafana_assets.py', 'w', encoding='utf-8') as f:
    f.write(text)
