# rules/components

Chỗ đăng ký component cho harness (`component_root`). Mã nguồn component nằm ở
`brand/components/` (Kit, token CSS, adapter). `rules/STYLE.md` và `rules/tokens.json`
là liên kết cứng tới `brand/STYLE.md` và `brand/tokens.json`: sửa ở `brand/`.
Nếu trình soạn thảo làm đứt liên kết, test `RulesMirrorTest` sẽ báo lệch.
