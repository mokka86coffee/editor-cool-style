package main

// The window of requests: a command copied in the browser ("Copy as cURL") taken apart into a request.
// The text is never run and goes nowhere: not to the network, the disk, the log or an error message, for it
// carries the cookies and the tokens of the owner. The program that sends gets the parts through its stdin.
//
// Two forms, told apart by the text: bash ('…', $'…', "…", \ at the end of a line) and cmd (^"…^", ^ before
// every special character and at the end of a line).

import (
	"encoding/base64"
	"net/url"
	"regexp"
	"strconv"
	"strings"
	"unicode/utf16"
)

// The answer of op reqcurl. Own are the headers of this request, Login all the others: the page keeps them once
// for the whole site (Origin) and replaces them with a fresh cURL. The order is that of the command.
type reqParsed struct {
	Method   string      `json:"method"`
	URL      string      `json:"url"`
	Origin   string      `json:"origin"`
	Own      [][2]string `json:"own"`
	Login    [][2]string `json:"login"`
	Body     string      `json:"body"`
	Insecure bool        `json:"insecure"`
}

// Long names of the short flags read here.
var reqLong = map[string]byte{
	"--header": 'H', "--cookie": 'b', "--request": 'X', "--user": 'u', "--user-agent": 'A', "--referer": 'e',
	"--data": 'd', "--data-raw": 'd', "--data-binary": 'd', "--data-ascii": 'd', "--insecure": 'k', "--head": 'I',
}

// Flags that are passed over together with their value: the value of --proxy must not become the address.
const reqValued = "HbXuAed" + "CDEFKPQTUYcmortwxyz"

var reqValuedLong = regexp.MustCompile(`^--(proxy|proxy-user|proxy-header|preproxy|socks\w+|output|output-dir|max-time|connect-timeout|connect-to|resolve|retry|retry-delay|retry-max-time|write-out|cookie-jar|config|form|form-string|data-urlencode|json|cacert|capath|cert|cert-type|key|key-type|pass|ciphers|interface|range|upload-file|max-redirs|limit-rate|noproxy|dns-servers|unix-socket|dump-header|trace|trace-ascii|stderr)$`)

// reqParse takes the command apart; false when it does not start with curl, has no http(s) address or breaks off
// inside a quote.
func reqParse(text string) (reqParsed, bool) {
	w, ok := reqWords(text)
	if !ok || len(w) == 0 {
		return reqParsed{}, false
	}
	if name := strings.ToLower(w[0]); name != "curl" && name != "curl.exe" {
		return reqParsed{}, false
	}
	q := reqParsed{Own: [][2]string{}, Login: [][2]string{}}
	head, data := false, []string(nil)

	flag := func(f byte, v string) {
		switch f {
		case 'H':
			if name, val, ok := reqHeader(v); ok {
				q.header(name, val)
			}
		case 'b':
			q.header("Cookie", v)
		case 'A':
			q.header("User-Agent", v)
		case 'e':
			q.header("Referer", v)
		case 'u':
			if !strings.Contains(v, ":") {
				v += ":"
			}
			q.header("Authorization", "Basic "+base64.StdEncoding.EncodeToString([]byte(v)))
		case 'X':
			q.Method = strings.ToUpper(v)
		case 'd':
			data = append(data, v)
		case 'k':
			q.Insecure = true
		case 'I':
			head = true
		}
	}

	addr := func(a string) {
		if q.URL == "" && reqOrigin(a) != "" {
			q.URL, q.Origin = a, reqOrigin(a)
		}
	}
	for i := 1; i < len(w); i++ {
		next := func() string { // the value of the flag: the next word, if there is one
			if i++; i < len(w) {
				return w[i]
			}
			return ""
		}
		a := w[i]
		switch {
		case a == "--url":
			addr(next())
		case strings.HasPrefix(a, "--"):
			f, known := reqLong[a]
			if known && strings.IndexByte(reqValued, f) >= 0 {
				if i+1 < len(w) {
					flag(f, next())
				}
			} else if known {
				flag(f, "")
			} else if reqValuedLong.MatchString(a) {
				next()
			}
		case strings.HasPrefix(a, "-"): // -k, -sSk, -X POST, -XPOST
			for j := 1; j < len(a); j++ {
				if strings.IndexByte(reqValued, a[j]) < 0 {
					flag(a[j], "")
					continue
				}
				if j+1 < len(a) {
					flag(a[j], a[j+1:])
				} else if i+1 < len(w) {
					flag(a[j], next())
				}
				break
			}
		default:
			addr(a)
		}
	}
	if q.URL == "" {
		return reqParsed{}, false
	}
	q.Body = strings.Join(data, "&")
	switch {
	case q.Method != "":
	case head:
		q.Method = "HEAD"
	case data != nil:
		q.Method = "POST"
	default:
		q.Method = "GET"
	}
	return q, true
}

// header puts a header into its list. Those that curl counts itself, and the packing nobody unpacks here, are dropped.
func (q *reqParsed) header(name, val string) {
	switch strings.ToLower(name) {
	case "host", "content-length", "accept-encoding":
	case "content-type", "accept":
		q.Own = append(q.Own, [2]string{name, val})
	default:
		q.Login = append(q.Login, [2]string{name, val})
	}
}

// reqHeader reads the value of -H as curl does: "Name: value"; "Name;" is a header with an empty value (the
// browser writes it so); "Name:" means "do not send it". The browser's own ":authority" and the like are no headers.
func reqHeader(s string) (name, val string, ok bool) {
	if name, val, ok = strings.Cut(s, ":"); ok {
		name, val = strings.TrimSpace(name), strings.TrimSpace(val)
		return name, val, name != "" && val != ""
	}
	name, ok = strings.CutSuffix(strings.TrimSpace(s), ";")
	return name, "", ok && name != ""
}

// reqOrigin is the site of an address, scheme + host + port, the same string as the page's new URL(addr).origin;
// "" when it is not an http(s) address. Only the host is parsed: a path the browser sends may be one that
// url.Parse refuses ("/100%").
func reqOrigin(addr string) string {
	scheme, rest, ok := strings.Cut(addr, "://")
	scheme = strings.ToLower(scheme)
	if !ok || scheme != "http" && scheme != "https" {
		return ""
	}
	if i := strings.IndexAny(rest, `/\?#`); i >= 0 {
		rest = rest[:i]
	}
	rest = strings.ToLower(rest[strings.LastIndexByte(rest, '@')+1:])
	u, err := url.Parse(scheme + "://" + rest)
	if err != nil || u.Hostname() == "" {
		return ""
	}
	host := u.Host
	if p := u.Port(); p == "" || scheme == "http" && p == "80" || scheme == "https" && p == "443" {
		host = strings.TrimSuffix(host, ":"+p)
	}
	return scheme + "://" + host
}

// reqWords splits the command into words with the quotes taken off; false when a quote is not closed.
func reqWords(s string) ([]string, bool) {
	s = strings.ReplaceAll(s, "\r\n", "\n")
	cmd := reqIsCmd(s)
	if cmd {
		s = reqUncaret(s)
	}
	var (
		out  []string
		b    strings.Builder
		open bool // a word has begun, an empty one ('') too
	)
	for i := 0; i < len(s); i++ {
		c := s[i]
		switch {
		case c == ' ' || c == '\t' || c == '\n' || c == '\r':
			if open {
				out, open = append(out, b.String()), false
				b.Reset()
			}
			continue
		case c == '"':
			n, ok := reqQuoted(&b, s[i+1:], cmd)
			if !ok {
				return nil, false
			}
			i += n
		case c == '\'' && !cmd:
			n := strings.IndexByte(s[i+1:], '\'')
			if n < 0 {
				return nil, false
			}
			b.WriteString(s[i+1 : i+1+n])
			i += n + 1
		case c == '$' && !cmd && strings.HasPrefix(s[i+1:], "'"):
			n, ok := reqAnsi(&b, s[i+2:])
			if !ok {
				return nil, false
			}
			i += n + 1
		case c == '\\' && !cmd:
			if i++; i >= len(s) || s[i] == '\n' {
				continue // the command goes on on the next line
			}
			b.WriteByte(s[i])
		default:
			b.WriteByte(c)
		}
		open = true
	}
	if open {
		out = append(out, b.String())
	}
	return out, true
}

// reqIsCmd: the cmd form has ^" or ^ at the end of a line. The browser's bash form opens with a single quote, and
// then a ^" is a part of the data.
func reqIsCmd(s string) bool {
	if i := strings.IndexAny(s, `'"`); i >= 0 && s[i] == '\'' {
		return false
	}
	return strings.Contains(s, `^"`) || strings.Contains(s, "^\n")
}

// reqUncaret takes off the layer of cmd: ^ and a new line go away (the new line after them is a part of the
// data), any other ^x is x.
func reqUncaret(s string) string {
	var b strings.Builder
	for i := 0; i < len(s); i++ {
		if s[i] == '^' {
			if i++; i < len(s) && s[i] == '\n' {
				if i++; i < len(s) && s[i] != '\n' {
					i--
					continue
				}
			}
			if i >= len(s) {
				break
			}
		}
		b.WriteByte(s[i])
	}
	return b.String()
}

// reqQuoted reads "…" from after the opening quote and returns how many bytes it took, the closing quote included.
// In cmd a backslash hides a quote and a backslash; in bash also $, ` and a new line.
func reqQuoted(b *strings.Builder, s string, cmd bool) (int, bool) {
	for i := 0; i < len(s); i++ {
		switch c := s[i]; {
		case c == '"':
			return i + 1, true
		case c == '\\' && i+1 < len(s) && (s[i+1] == '"' || s[i+1] == '\\' || !cmd && strings.IndexByte("$`\n", s[i+1]) >= 0):
			if i++; s[i] != '\n' {
				b.WriteByte(s[i])
			}
		default:
			b.WriteByte(c)
		}
	}
	return 0, false
}

// reqAnsi reads $'…' from after the opening quote, as reqQuoted does. Letters outside ASCII come as \uXXXX, the
// rare ones as two of them in a row.
func reqAnsi(b *strings.Builder, s string) (int, bool) {
	hex := func(from, n int) (rune, bool) {
		if from+n > len(s) {
			return 0, false
		}
		v, err := strconv.ParseUint(s[from:from+n], 16, 32)
		return rune(v), err == nil
	}
	for i := 0; i < len(s); i++ {
		if s[i] == '\'' {
			return i + 1, true
		}
		if s[i] != '\\' || i+1 >= len(s) {
			b.WriteByte(s[i])
			continue
		}
		i++
		switch c := s[i]; c {
		case 'n':
			b.WriteByte('\n')
		case 'r':
			b.WriteByte('\r')
		case 't':
			b.WriteByte('\t')
		case '\\', '\'', '"':
			b.WriteByte(c)
		case 'x':
			if v, ok := hex(i+1, 2); ok {
				b.WriteByte(byte(v))
				i += 2
			} else {
				b.WriteString(`\x`)
			}
		case 'u':
			v, ok := hex(i+1, 4)
			if !ok {
				b.WriteString(`\u`)
				continue
			}
			i += 4
			if utf16.IsSurrogate(v) && strings.HasPrefix(s[i+1:], `\u`) {
				if low, ok := hex(i+3, 4); ok && utf16.IsSurrogate(low) {
					v = utf16.DecodeRune(v, low)
					i += 6
				}
			}
			b.WriteRune(v)
		default:
			b.WriteByte('\\')
			b.WriteByte(c)
		}
	}
	return 0, false
}
