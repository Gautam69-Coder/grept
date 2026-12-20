Name:           grept-release
Version:        1.0.1
Release:        1
Summary:        YUM repository configuration for grept CLI

License:        MIT
URL:            https://github.com/Gautam69-Coder/grept
Source0:        grept.repo

BuildArch:      noarch

%description
Installs /etc/yum.repos.d/grept.repo so you can run:
  sudo yum install -y grept

%prep
cp %{SOURCE0} .

%build
sed -i 's/\r$//' grept.repo

%install
rm -rf %{buildroot}
install -Dm0644 grept.repo %{buildroot}%{_sysconfdir}/yum.repos.d/grept.repo

%files
%config(noreplace) %{_sysconfdir}/yum.repos.d/grept.repo

%changelog
* Sun Dec 20 2026 grept maintainers <noreply@example.com> - 1.0.1-1
- Initial grept-release YUM repository package
