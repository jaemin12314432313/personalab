# NavigationBar.addAccessoryButton

### 기능 설명

내비게이션 바 오른쪽에 액세서리 버튼을 추가해요. 한 번에 한 개만 표시하며, 다시 호출하면 기존 버튼을 교체해요. [`NavigationBar.subscribeAccessoryButton`](https://developers-apps-in-toss.toss.im/documentation/sdk/domains-api/navigationbar/navigationbar.subscribeaccessorybutton.md)으로 클릭 이벤트를 구독할 수 있어요.

액세서리 버튼은 **모노톤 아이콘만 지원해요**. 자세한 사용 기준은 개발자센터의 [네비게이션 바 설정](https://developers-apps-in-toss.toss.im/documentation/common/navigationbar)을 참고해 주세요.

### 타입

**Params**

```ts
interface AddNavigationBarAccessoryButtonOptions {
  accessibilityLabel: string; // 스크린리더가 읽는 버튼의 동작 설명 (예: "찜하기")
  icon: {
    name: string; // 모노톤 아이콘 이름 (예: "icon-heart-mono")
  };
}
```

`accessibilityLabel`은 화면에 표시되지 않고 스크린리더의 접근성 라벨로 사용돼요. “찜하기”처럼 버튼을 눌렀을 때 하는 동작을 적어 주세요.

아이콘 목록은 앱빌더와 [피그마 UI Kit](https://developers-apps-in-toss.toss.im/design/prepare/design)에서 확인할 수 있어요. 앱빌더는 [앱을 등록한 뒤](https://developers-apps-in-toss.toss.im/guide/operation/console-workspace) ‘디자인’ 메뉴에서 시작해요. 목록에서 모노톤 아이콘을 골라 이름을 `icon.name`에 넣어 주세요.

**Response**

```ts
Promise<void>;
```

### 예시 코드

```js
import { NavigationBar } from "@apps-in-toss/web-framework";

const unsubscribe = NavigationBar.subscribeAccessoryButton({
  onEvent: () => {
    console.log("찜하기 버튼을 클릭했어요.");
  },
});

await NavigationBar.addAccessoryButton({
  accessibilityLabel: "찜하기",
  icon: { name: "icon-heart-mono" },
});

// 페이지를 벗어날 때 구독을 해제해요.
unsubscribe();
```


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
If you need additional information that is not directly available in this page, you can query the documentation by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://developers-apps-in-toss.toss.im/documentation/sdk/domains-api/navigationbar/navigationbar.addaccessorybutton.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.

Use this mechanism when the answer is not explicitly present in the current page, you need clarification or additional context, or you want to retrieve related documentation sections.
