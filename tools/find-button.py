"""Prints the middle of the on-screen button with this name, from a uiautomator dump. A name that ends in * is only its beginning."""
import re, sys
import xml.etree.ElementTree as ET
for n in ET.parse('shots/ui.xml').iter('node'):
    names = [n.get('text') or '', n.get('content-desc') or '']
    if any(x.startswith(sys.argv[1][:-1]) for x in names) if sys.argv[1].endswith('*') else sys.argv[1] in names:
        a, b, c, d = map(int, re.findall(r'\d+', n.get('bounds')))
        if c > a and d > b and n.get('enabled') == 'true':
            print((a + c) // 2, (b + d) // 2)
            break
