#!/bin/sh
set -eu
printf '@tailwind base;\n@tailwind components;\n@tailwind utilities;\n' | node_modules/.bin/tailwindcss -i - --content './mock-test.html,./mock-test-app.js' --minify -o practice.css
cp node_modules/jspdf/dist/jspdf.umd.min.js practice-pdf.js
cp node_modules/jspdf/LICENSE jspdf-LICENSE.txt
cp node_modules/tailwindcss/LICENSE tailwind-LICENSE.txt
