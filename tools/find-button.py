"""Prints the middle of the on-screen button with this name, from a uiautomator dump."""
import re, sys
import xml.etree.ElementTree as ET
for n in ET.parse('shots/ui.xml').iter('node'):
    if sys.argv[1] in (n.get('text'), n.get('content-desc')):
        a, b, c, d = map(int, re.findall(r'\d+', n.get('bounds')))
        if c > a and d > b and n.get('enabled') == 'true':
            print((a + c) // 2, (b + d) // 2)
            break
