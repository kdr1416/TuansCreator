# engines/remotion — footage-edit

Remotion engine for the `footage-edit` profile. Package riêng (node_modules riêng); `package.json` gốc và luồng explainer không đổi.
Nhận diện dùng chung Kit: `edopi-tokens.css`, Barlow, `captionBar`, `EDOPI.math` (chép/nhập trực tiếp từ `brand/`).

Trên Windows, từ gốc repo:

```powershell
python -B -m tools.lint_edit --episode <id>
python -B -m tools.build_edit --episode <id>          # -> episodes/<id>/build/props.json
cd engines/remotion
npm install                                           # lần đầu; commit package-lock.json
npm run sync -- --episode <id>                        # Kit + Barlow + media đã duyệt -> public/
npx remotion studio src/index.ts --props=../../episodes/<id>/build/props.json
npx remotion render src/index.ts Episode ../../episodes/<id>/output/final.mp4 --props=../../episodes/<id>/build/props.json
```

Quy trình đầy đủ: `core/profiles/footage-edit/PROFILE.md` và các skill theo cổng trong `core/WORKFLOW.md` (`video-script`, `video-voice`, `video-build`, `video-review`).
