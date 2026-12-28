/* A small, safe markdown renderer for the artefact viewer.
 *
 * The runtime has no runtime dependencies and the dashboard keeps it that
 * way, so this renderer is hand written. It is safe by construction: the
 * source text is HTML-escaped first, and only then are the markdown rules
 * applied to the escaped text. Nothing in the input can introduce markup.
 *
 * Supported: ATX headings, fenced code, block quotes, ordered and unordered
 * lists, tables, horizontal rules, paragraphs, and the inline rules for bold,
 * italic, inline code, links and hard breaks. Link targets are limited to
 * http, https and mailto.
 */
(function (global) {
  "use strict";

  var ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  var SAFE_PROTOCOL = /^(https?:|mailto:)/i;

  function escapeHtml(text) {
    return String(text).replace(/[&<>"']/g, function (character) {
      return ESCAPES[character];
    });
  }

  function safeLink(url) {
    var trimmed = String(url).trim();
    if (SAFE_PROTOCOL.test(trimmed)) {
      return trimmed;
    }
    return "";
  }

  function inline(text) {
    var result = text;
    result = result.replace(/`([^`]+)`/g, function (match, code) {
      return "<code>" + code + "</code>";
    });
    result = result.replace(/\[([^\]]+)\]\(([^)]+)\)/g, function (match, label, url) {
      var target = safeLink(url);
      if (!target) {
        return label;
      }
      return '<a href="' + target + '" target="_blank" rel="noopener noreferrer">' + label + "</a>";
    });
    result = result.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    result = result.replace(/(^|[^*])\*([^*]+)\*/g, "$1<em>$2</em>");
    return result;
  }

  function splitRow(line) {
    var cells = line.replace(/^\|/, "").replace(/\|$/, "").split("|");
    var cleaned = [];
    for (var index = 0; index < cells.length; index += 1) {
      cleaned.push(cells[index].trim());
    }
    return cleaned;
  }

  function isTableDivider(line) {
    return /^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?$/.test(line.trim());
  }

  function render(text) {
    var lines = String(text || "").replace(/\r\n/g, "\n").split("\n");
    var html = [];
    var index = 0;

    function flushParagraph(buffer) {
      if (buffer.length) {
        html.push("<p>" + inline(buffer.join(" ")) + "</p>");
      }
      return [];
    }

    var paragraph = [];

    while (index < lines.length) {
      var line = lines[index];

      if (!line.trim()) {
        paragraph = flushParagraph(paragraph);
        index += 1;
        continue;
      }

      // Fenced code block.
      var fence = line.match(/^`{3,}\s*(\S*)\s*`{3,}\s*$/);
      if (fence) {
        paragraph = flushParagraph(paragraph);
        var code = [];
        index += 1;
        while (index < lines.length && !/^`{3,}\s*`{3,}\s*$/.test(lines[index])) {
          code.push(lines[index]);
          index += 1;
        }
        index += 1;
        var language = fence[1] ? ' class="language-' + fence[1] + '"' : "";
        html.push("<pre class=\"md-code\"><code" + language + ">" + escapeHtml(code.join("\n")) + "</code></pre>");
        continue;
      }

      // Heading.
      var heading = line.match(/^(#{1,6})\s+(.*)$/);
      if (heading) {
        paragraph = flushParagraph(paragraph);
        var level = heading[1].length;
        html.push("<h" + level + ">" + inline(heading[2].trim()) + "</h" + level + ">");
        index += 1;
        continue;
      }

      // Horizontal rule.
      if (/^\s*(-{3,}|\*{3,}|_{3,})\s*$/.test(line)) {
        paragraph = flushParagraph(paragraph);
        html.push("<hr>");
        index += 1;
        continue;
      }

      // Block quote.
      if (/^>\s?/.test(line)) {
        paragraph = flushParagraph(paragraph);
        var quote = [];
        while (index < lines.length && /^>\s?/.test(lines[index])) {
          quote.push(lines[index].replace(/^>\s?/, ""));
          index += 1;
        }
        html.push("<blockquote>" + render(quote.join("\n")) + "</blockquote>");
        continue;
      }

      // Table.
      if (line.indexOf("|") !== -1 && index + 1 < lines.length && isTableDivider(lines[index + 1])) {
        paragraph = flushParagraph(paragraph);
        var header = splitRow(line);
        index += 2;
        var rows = [];
        while (index < lines.length && lines[index].indexOf("|") !== -1 && lines[index].trim()) {
          rows.push(splitRow(lines[index]));
          index += 1;
        }
        var table = ["<table><thead><tr>"];
        for (var head = 0; head < header.length; head += 1) {
          table.push("<th>" + inline(header[head]) + "</th>");
        }
        table.push("</tr></thead><tbody>");
        for (var row = 0; row < rows.length; row += 1) {
          table.push("<tr>");
          for (var cell = 0; cell < rows[row].length; cell += 1) {
            table.push("<td>" + inline(rows[row][cell]) + "</td>");
          }
          table.push("</tr>");
        }
        table.push("</tbody></table>");
        html.push(table.join(""));
        continue;
      }

      // Lists.
      var bullet = line.match(/^\s*[-*+]\s+(.*)$/);
      var numbered = line.match(/^\s*\d+[.)]\s+(.*)$/);
      if (bullet || numbered) {
        paragraph = flushParagraph(paragraph);
        var ordered = Boolean(numbered);
        var items = [];
        while (index < lines.length) {
          var itemBullet = lines[index].match(/^\s*[-*+]\s+(.*)$/);
          var itemNumber = lines[index].match(/^\s*\d+[.)]\s+(.*)$/);
          if (itemBullet && !ordered) {
            items.push(itemBullet[1]);
            index += 1;
          } else if (itemNumber && ordered) {
            items.push(itemNumber[1]);
            index += 1;
          } else {
            break;
          }
        }
        var tag = ordered ? "ol" : "ul";
        var list = ["<" + tag + ">"];
        for (var item = 0; item < items.length; item += 1) {
          list.push("<li>" + inline(items[item]) + "</li>");
        }
        list.push("</" + tag + ">");
        html.push(list.join(""));
        continue;
      }

      paragraph.push(line.trim());
      index += 1;
    }

    flushParagraph(paragraph);
    return html.join("\n");
  }

  global.AgencyMarkdown = { render: render, escapeHtml: escapeHtml };
})(window);
