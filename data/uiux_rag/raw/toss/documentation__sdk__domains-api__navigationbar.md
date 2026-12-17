# NavigationBar

네비게이션 바의 모양과 버튼 구성을 바꿔요.

### API 목록

| API                                      | 설명                            | 상세                                                                                                                                                        |
| ---------------------------------------- | ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `NavigationBar.setOptions`               | 버튼·타이틀 표시, 투명 여부, 배경색·테마를 바꿔요 | [setOptions](https://developers-apps-in-toss.toss.im/documentation/sdk/domains-api/navigationbar/navigationbar.setoptions.md)                             |
| `NavigationBar.addAccessoryButton`       | 액세서리 버튼을 추가해요                 | [addAccessoryButton](https://developers-apps-in-toss.toss.im/documentation/sdk/domains-api/navigationbar/navigationbar.addaccessorybutton.md)             |
| `NavigationBar.removeAccessoryButton`    | 액세서리 버튼을 제거해요                 | [removeAccessoryButton](https://developers-apps-in-toss.toss.im/documentation/sdk/domains-api/navigationbar/navigationbar.removeaccessorybutton.md)       |
| `NavigationBar.subscribeAccessoryButton` | 액세서리 버튼 클릭을 구독해요              | [subscribeAccessoryButton](https://developers-apps-in-toss.toss.im/documentation/sdk/domains-api/navigationbar/navigationbar.subscribeaccessorybutton.md) |

### 초기 버튼 설정

미니앱을 열 때부터 액세서리 버튼을 표시하려면 `apps-in-toss.config.ts`의 `navigationBar.initialAccessoryButton`을 설정해요.

```ts
import { defineConfig } from "@apps-in-toss/web-framework/config";

export default defineConfig({
  appName: "my-app",
  permissions: [],
  navigationBar: {
    initialAccessoryButton: {
      accessibilityLabel: "찜하기",
      icon: { name: "icon-heart-mono" },
    },
  },
});
```

클릭 이벤트는 [NavigationBar.subscribeAccessoryButton](https://developers-apps-in-toss.toss.im/documentation/sdk/domains-api/navigationbar/navigationbar.subscribeaccessorybutton.md)으로 구독해요. 아이콘 선택 방법은 [NavigationBar.addAccessoryButton](https://developers-apps-in-toss.toss.im/documentation/sdk/domains-api/navigationbar/navigationbar.addaccessorybutton.md)을 참고해 주세요.


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
If you need additional information that is not directly available in this page, you can query the documentation by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://developers-apps-in-toss.toss.im/documentation/sdk/domains-api/navigationbar.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.

Use this mechanism when the answer is not explicitly present in the current page, you need clarification or additional context, or you want to retrieve related documentation sections.