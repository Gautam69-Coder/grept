Name:           grept
Version:        1.0.0
Release:        1
Summary:        Linux terminal AI chatbot CLI for ok-yt82.onrender.com

License:        MIT
URL:            https://github.com/Gautam69-Coder/grept
Source0:        %{name}-%{version}.tar.gz

BuildArch:      noarch
Requires:       python3

%description
grept is a lightweight Linux terminal AI chatbot CLI that connects to
the hosted Groq Express backend (https://ok-yt82.onrender.com/api/chat).
Supports interactive --ls>/--s> chat mode, one-shot questions, and piped stdin.

%prep
%setup -q

%build
sed -i 's/\r$//' cli/grept.py

%install
rm -rf %{buildroot}
install -Dm0755 cli/grept.py %{buildroot}%{_bindir}/grept

%files
%{_bindir}/grept
%doc README.md

%changelog
* Sat Dec 19 2026 grept maintainers <noreply@example.com> - 1.0.0-1
- Initial RPM release for grept terminal AI CLI
