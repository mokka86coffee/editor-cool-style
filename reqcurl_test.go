package main

// The pasted cURL (reqcurl.go): both forms of the browser's "Copy as cURL", the flags, the split of the headers.
// Every value here is made up; nothing goes to the network.

import (
	"encoding/json"
	"reflect"
	"strings"
	"testing"
)

type reqH = [][2]string

func TestReqCurl(t *testing.T) {
	const u = "https://api.example.test/v1/orders"
	const o = "https://api.example.test"
	const demo = "demo-value-not-real"
	accept := [2]string{"Accept", "application/json"}
	ctype := [2]string{"Content-Type", "application/json"}

	for _, c := range []struct {
		name, text string
		want       reqParsed
	}{
		{"bash GET, cookie from -b, :authority dropped",
			`curl '` + u + `?a=1&b=%D0%9F' \
  -H ':authority: api.example.test' \
  -H 'accept: application/json' \
  -b 'sid=` + demo + `; t=1' \
  -H 'x-session: ` + demo + `' \
  --compressed`,
			reqParsed{Method: "GET", URL: u + "?a=1&b=%D0%9F", Origin: o, Own: reqH{{"accept", "application/json"}},
				Login: reqH{{"Cookie", "sid=" + demo + "; t=1"}, {"x-session", demo}}}},
		{"cookie from -H",
			`curl ` + u + ` -H 'cookie: sid=` + demo + `'`,
			reqParsed{Method: "GET", URL: u, Origin: o, Login: reqH{{"cookie", "sid=" + demo}}}},
		{"bash POST, $'…' with escapes",
			`curl '` + u + `' -H 'Content-Type: application/json' --data-raw $'{"a":"\u041f\u0440\u0438\u0432\u0435\u0442, it\'s \u0021 \ud83d\ude00","b":"x\\ny \\"q\\"","c":"C:\\\\dir"}\r\n\t\xd0\x9f'`,
			reqParsed{Method: "POST", URL: u, Origin: o, Own: reqH{ctype},
				Body: `{"a":"Привет, it's ! 😀","b":"x\ny \"q\"","c":"C:\\dir"}` + "\r\n\tП"}},
		{"bash POST, letters, quotes, a backslash and a new line as they are",
			`curl '` + u + `' --data-raw '{"a":"Привет, \"мир\"",` + "\n" + `  "re":"^\\d ^"}'`,
			reqParsed{Method: "POST", URL: u, Origin: o, Body: `{"a":"Привет, \"мир\"",` + "\n" + `  "re":"^\\d ^"}`}},
		{"bash double quotes, glued parts, a backslash outside quotes",
			`curl "` + u + `" -H "X-A: \"q\" \$5 \\ \d" -H 'X-B: it'\''s' -d a\ b`,
			reqParsed{Method: "POST", URL: u, Origin: o, Login: reqH{{"X-A", `"q" $5 \ \d`}, {"X-B", "it's"}}, Body: "a b"}},
		{"cmd POST",
			`curl ^"` + u + `?q=a^%^3Db^&n=1^" ^
  -H ^"Accept: application/json^" ^
  -b ^"sid=` + demo + `; p=^%^7B^" ^
  -H ^"Content-Type: application/json^" ^
  --data-raw ^"^{^\^"a^\^":^\^"^П^р^и^в^е^т, it's 100^%^\^",^\^"d^\^":^\^"C:^\^\^\^\dir^\^"^}^"`,
			reqParsed{Method: "POST", URL: u + "?q=a%3Db&n=1", Origin: o, Own: reqH{accept, ctype},
				Login: reqH{{"Cookie", "sid=" + demo + "; p=%7B"}}, Body: `{"a":"Привет, it's 100%","d":"C:\\dir"}`}},
		{"cmd PUT with CRLF, -u, ^^, a new line in the body, bare backslashes",
			strings.ReplaceAll(`curl ^"`+u+`^" ^
  -X ^"PUT^" ^
  -u ^"demo:not-real^" ^
  --data-raw ^"^{^

  ^\^"re^\^":^\^"^^a^\^", C:\\dir^

^}^" ^
  --insecure`, "\n", "\r\n"),
			reqParsed{Method: "PUT", URL: u, Origin: o, Login: reqH{{"Authorization", "Basic ZGVtbzpub3QtcmVhbA=="}},
				Body: "{\n  \"re\":\"^a\", C:\\dir\n}", Insecure: true}},
		{"cmd as Chrome 154 on Windows copies it, pasted into a field of one line: ^ and spaces between the words",
			`curl ^"https://api.example.test/v1/check^" ^   -H ^"accept: application/json^" ^   -H ^"sec-ch-ua-platform: ^\^"Windows^\^"^" ^   -H ^"sec-fetch-dest: empty^" ^   -H ^"user-agent: Mozilla/5.0 ^(Windows NT 10.0; Win64; x64^) AppleWebKit/537.36 ^(KHTML, like Gecko^) Chrome/154.0.0.0 Safari/537.36^" ^   -H ^"x-request-id: 0000000000000000^" ^   -H ^"x-demo-subset;^" ^   --data-raw ^"^{^\^"code^\^":^\^"1042^\^",^\^"kind^\^":^\^"demo^\^"^}^" ^   --insecure`,
			reqParsed{Method: "POST", URL: "https://api.example.test/v1/check", Origin: o, Own: reqH{{"accept", "application/json"}},
				Login: reqH{{"sec-ch-ua-platform", `"Windows"`}, {"sec-fetch-dest", "empty"},
					{"user-agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36"},
					{"x-request-id", "0000000000000000"}, {"x-demo-subset", ""}},
				Body: `{"code":"1042","kind":"demo"}`, Insecure: true}},
		{"the example of the mockup",
			`curl '` + u + `' -H 'Accept: application/json' -H 'Content-Type: application/json' -H 'Origin: https://portal.example.test' -H 'Referer: https://portal.example.test/' -H 'User-Agent: Mozilla/5.0' -b '` + demo + `' -H 'X-Session: ` + demo + `' --data-raw '{"clientId": 1042}'`,
			reqParsed{Method: "POST", URL: u, Origin: o, Own: reqH{accept, ctype},
				Login: reqH{{"Origin", "https://portal.example.test"}, {"Referer", "https://portal.example.test/"},
					{"User-Agent", "Mozilla/5.0"}, {"Cookie", demo}, {"X-Session", demo}}, Body: `{"clientId": 1042}`}},
		{"headers dropped, empty, broken",
			`curl ` + u + ` -H 'Host: x.example.test' -H 'content-length: 5' -H 'Accept-Encoding: gzip' -H 'X-Empty;' -H 'X-Off:' -H broken -H 'X-T:  a:b '`,
			reqParsed{Method: "GET", URL: u, Origin: o, Login: reqH{{"X-Empty", ""}, {"X-T", "a:b"}}}},
		{"several -d, -A, -e, --url",
			`curl -d a=1 --data b=2 --data-binary c=3 -A demo -e https://portal.example.test/ --url ` + u,
			reqParsed{Method: "POST", URL: u, Origin: o, Login: reqH{{"User-Agent", "demo"}, {"Referer", "https://portal.example.test/"}}, Body: "a=1&b=2&c=3"}},
		{"-X over the body, glued short flags",
			`curl.exe -sSkXpatch ` + u + ` -d{} '-HX-A: 1'`,
			reqParsed{Method: "PATCH", URL: u, Origin: o, Login: reqH{{"X-A", "1"}}, Body: "{}", Insecure: true}},
		{"an empty body is still a POST",
			`curl ` + u + ` --data-raw ''`, reqParsed{Method: "POST", URL: u, Origin: o}},
		{"-I", `curl -I ` + u, reqParsed{Method: "HEAD", URL: u, Origin: o}},
		{"unknown flags, the values of flags are not the address",
			`curl --no-such-flag -L --max-time 30 -x http://proxy.example.test:3128 -o out.txt --http2 ` + u + ` -H`,
			reqParsed{Method: "GET", URL: u, Origin: o}},
	} {
		got, ok := reqParse(c.text)
		if !ok {
			t.Errorf("%s: not parsed", c.name)
			continue
		}
		if c.want.Own == nil {
			c.want.Own = reqH{}
		}
		if c.want.Login == nil {
			c.want.Login = reqH{}
		}
		if !reflect.DeepEqual(got, c.want) {
			t.Errorf("%s:\n got %#v\nwant %#v", c.name, got, c.want)
		}
	}
}

func TestReqCurlNot(t *testing.T) {
	for _, s := range []string{
		"", "  \n ", "curl", "curl -H", "привет", "fetch('https://api.example.test/')", "wget https://api.example.test/",
		"curl api.example.test", "curl ftp://api.example.test/", "curl https://", "curl 'https:///x'",
		"curl 'https://api.example.test/", `curl "https://api.example.test/`, `curl $'https://api.example.test/\`,
		`curl ^"https://api.example.test/^`, `curl $'https://api.example.test/\u04`, "curlhttps://api.example.test/",
	} {
		if got, ok := reqParse(s); ok || !reflect.DeepEqual(got, reqParsed{}) {
			t.Errorf("%q: parsed as %#v", s, got)
		}
	}
}

// the site must be the same string as the page's new URL(url).origin
func TestReqOrigin(t *testing.T) {
	for in, want := range map[string]string{
		"https://api.example.test":                  "https://api.example.test",
		"HTTPS://API.Example.test:443/a?b":          "https://api.example.test",
		"http://api.example.test:80/":               "http://api.example.test",
		"http://api.example.test:443/":              "http://api.example.test:443",
		"http://api.example.test:8080?x=/@y":        "http://api.example.test:8080",
		"https://demo:not-real@api.example.test/x@": "https://api.example.test",
		"https://api.example.test/100%/[1]#z":       "https://api.example.test",
		"http://[::1]:8080/":                        "http://[::1]:8080",
		"http://api.example.test:port/":             "",
		"http://:80/":                               "",
	} {
		if got := reqOrigin(in); got != want {
			t.Errorf("%s: %q, want %q", in, got, want)
		}
	}
}

// the names of the fields are the protocol of op reqcurl; an empty list is [], not null
func TestReqCurlJSON(t *testing.T) {
	q, _ := reqParse("curl http://example.test/")
	b, _ := json.Marshal(q)
	if want := `{"method":"GET","url":"http://example.test/","origin":"http://example.test","own":[],"login":[],"body":"","insecure":false}`; string(b) != want {
		t.Errorf("got %s\nwant %s", b, want)
	}
}
