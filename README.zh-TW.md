# Hermes Agent × NCHC

[English](README.md)

透過 Hermes Agent 使用 NCHC GenAI Portal 提供的模型。

## 快速開始

支援 **Linux、macOS 與 WSL2**。需先安裝 Git 和 curl。

```bash
curl -fsSL https://raw.githubusercontent.com/princesswinnie1122/hermes-agent-nchc/main/install.sh | bash
```

依提示輸入自己的 NCHC API key，輸入時不會顯示。安裝程式會自動完成下載與設定。

完成後開啟新的終端機，開始對話：

```bash
hermes
```

## API key

金鑰請向 [NCHC GenAI Portal](https://portal.genai.nchc.org.tw/) 或帳號管理員申請。

金鑰儲存在 `~/.hermes/.env`。如果安裝時跳過輸入，打開該檔案補上 `NCHC_API_KEY` 即可。空白範本在 [`.env.example`](.env.example)。請勿將真實金鑰提交到 Git。

## 常用指令

| 指令 | 用途 |
| --- | --- |
| `hermes model` | 切換模型或供應商 |
| `hermes status` | 查看目前設定 |
| `hermes doctor` | 檢查問題 |
| `hermes setup gateway` | 設定通訊軟體整合 |

<details>
<summary>其他安裝選項</summary>

已經下載 repo？在專案資料夾內執行 `bash setup-hermes.sh`。

加上 `--all` 可安裝選用整合套件；`--non-interactive` 可略過互動詢問。若要使用獨立設定目錄，請在安裝與執行前設定 `HERMES_HOME`。

</details>

## 授權

基於 [Nous Research 的 Hermes Agent](https://github.com/NousResearch/hermes-agent)，採 [MIT License](LICENSE)。
