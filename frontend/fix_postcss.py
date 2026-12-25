#!/usr/bin/env python3
import os

# Write postcss.config.cjs - simple CommonJS exports
content = 'module.exports = require("tailwindcss");\n'
with open('e:/Development/JobPilotAI/frontend/postcss.config.cjs', 'w', encoding='utf-8', newline='\n') as f:
    f.write(content)
print('Written postcss.config.cjs')