# 디자인 도구

### 피그마

제공된 라이브러리에 있는 TDS 컴포넌트로 디자인하는 것을 권장해요. UI 스타일 개발에 신경쓰지 않고 개발 문서에 있는 코드를 토대로 빠르게 개발할 수 있어요.

{% hint style="info" %}
**라이선스 안내**

본 UI Kit을 사용함으로써, 본 UI Kit에 포함된 라이선스의 조건에 동의하는 것으로 간주됩니다.
{% endhint %}

***

**파일 직접 다운로드**

UI Kit `.fig` 파일을 다운로드 후 라이브러리에 연결해 사용해요.

**1. 파일 다운로드**

여기서 파일을 다운로드 해주세요.

{% file src="/files/zd1X6DLfKW7TVyS3p5HH" %}

{% hint style="info" %}
**유의사항**

* UI Kit에 적용된 Semantic Color는 현재 버전의 코드와 일치하지 않아요.
* Figma와 Toss 앱에서 서로 다른 Font Family를 사용하고 있어요. Toss Product Sans는 별도 자산으로 배포가 어려워, Figma에서는 SF Pro를 사용해요.\
  Toss 앱에서는 Font Family가 자동으로 Toss Product Sans로 적용되니 참고해 주세요.
  {% endhint %}

**2. 파일 가져오기**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FLUw6DZX9BDDGGoOyHNNz%2Fimage.png?alt=media&#x26;token=da97e40e-94eb-4943-934b-702507808071" alt=""><figcaption></figcaption></figure>

1. 피그마를 실행한 후 상단 메뉴에서 Import 버튼을 클릭해요.
2. 다운로드한 `TDS_Mobile_for_Apps_in_Toss_(2602).fig` 파일을 선택하거나 창으로 드래그&드롭 해주세요.
3. 선택한 프로젝트 또는 Drafts 폴더 안에 파일이 생성돼요.

**3. 라이브러리로 연결 (Publish)**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2Fwc9llg7td8bjGkPlhaIs%2Fimage.png?alt=media&#x26;token=82f9f750-1f25-411c-aa88-9b59052184f1" alt=""><figcaption></figcaption></figure>

1. 불러온 파일을 열고, 왼쪽 패널에서 Assets 탭을 클릭해요.
2. 오른쪽 상단( 📚 ) 아이콘을 클릭하여 Manage libraries 창을 열어주세요.
3. 파일 옆의 Publish 버튼을 눌러 "이 파일을 라이브러리로 사용"하도록 설정해 주세요.

> 🔸 Publish 전: 다운로드 파일 안에서만 사용 가능\
> 🔸 Publish 후: 다른 피그마 디자인 파일에서도 사용 가능

**4. 컴포넌트 연결 후 사용**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FTRkezrK0UwOgbHIhT4zX%2Fimage.png?alt=media&#x26;token=377f054b-a81f-45b2-9991-d296afa9c9bc" alt=""><figcaption></figcaption></figure>

1. 작업장 왼쪽 패널의 Asset 탭을 눌러주세요.
2. TDS Library 파일이 활성화되어 있지 않다면 Add to file버튼을 클릭해주세요
3. Assets 탭에서 버튼, 아이콘, 색상 등 필요한 컴포넌트를 드래그해서 사용해 주세요.

{% hint style="info" %}
**자동 업데이트는 불가해요**

새 버전이 나오면, 다시 파일을 다운로드 해야해요. 새로운 버전이 나올 경우 공지해 드릴 예정이에요.
{% endhint %}

***

**디자인할 때 꼭 지켜주세요**

아래 항목들은 실제 개발과의 정합성을 맞추기 위해 특히 중요한 기준이에요.

1. 모든 화면의 최상단에는 **❖ Navigation** 컴포넌트를 반드시 사용해 주세요. 필수 컴포넌트가 이미 포함된 🌈 **Screen**을 꺼내 쓰면 더 편리해요.
2. 가능한 한 **오른쪽 패널에서만 속성을 조작**해 주세요. 캔버스에서 직접 수정하면 코드에 없는 속성이 생겨 개발 시 구현이 어렵거나 시간이 오래 걸릴 수 있어요.
3. 화면은 **가로 375px 기준**으로 작업해 주세요. 다른 크기도 가능하지만, **❖ Keypad** 처럼 반응형을 지원하지 않는 컴포넌트가 있어 불편할 수 있어요.
4. 화면 상단에는 **❖ Top,** 그 아래에는 **❖ ListRow**를 사용하면 대부분의 화면을 빠르게 구성할 수 있어요.
5. 대부분의 TDS 컴포넌트에는 기본 패딩이 포함돼 있어서 gap 없이 붙여서 사용해도 자연스럽게 보여요. 예를 들어, **❖ ListRow**에는 S, M, L, XL 네 가지 상하 패딩 옵션이 있어요. 그래도 간격 조절이 필요하다면 오토레이아웃의 gap을 사용해주세요.

***

**자주 묻는 질문**

<details>

<summary>컴포넌트가 원하는 대로 동작하지 않아요.</summary>

[개발자 커뮤니티](https://techchat-apps-in-toss.toss.im/)로 문의해 주세요. 빠르게 도와드릴게요.

</details>

<details>

<summary>원하는 컴포넌트가 없어요.</summary>

대부분의 UI는 TDS 컴포넌트로 대체할 수 있어요. 예를 들어 Card UI 대신 🔵 Mobile\_ListRow를 사용할 수 있어요.

그래도 필요한 컴포넌트가 없다면 채널톡으로 요청해 주세요. 가능한 빠르게 검토할게요.

직접 디자인할 수도 있지만, 다른 TDS 컴포넌트와 어울리게 만들어 주세요.

</details>

<details>

<summary>Toss Product Sans 폰트는 설치해야 하나요?</summary>

각 컴포넌트에 이미 폰트가 적용돼 있어서 별도 설치 없이 사용할 수 있어요.

Missing Fonts로 보여도 실제 사용에는 문제가 없어요.

</details>

<details>

<summary>TDS 컴포넌트를 분리해서 써도 되나요?</summary>

가능하지만 신중하게 판단해 주세요.

컴포넌트를 깨서 일부만 사용하면 개발 시 별도의 코드를 작성해야 해요.

</details>

<details>

<summary>아이콘 색상이 이상해요.</summary>

가끔 발생하는 버그예요. 알맞은 색상으로 수정해서 사용해 주세요.

</details>

<details>

<summary>아이콘이 한글로 검색되지 않아요.</summary>

영어로 검색하거나 유니코드로 검색해 주세요.

피그마의 한계로 현재는 개선이 어려워요.

</details>

<details>

<summary>어떤 디자인이든 토스 앱에 배포할 수 있나요?</summary>

원칙적으로 가능하지만, 심사 과정에서 부적절하거나 사용성을 크게 해치는 경우에는 반려될 수 있어요.

</details>

<details>

<summary>다크 모드는 어떻게 대응하나요?</summary>

다크 모드는 추후 지원할 예정이에요. 지금은 라이트 모드 기준으로만 디자인해 주세요.

</details>

<details>

<summary>더 궁금한 점이 있어요.</summary>

[개발자 커뮤니티](https://techchat-apps-in-toss.toss.im/)로 언제든 문의해 주세요.

</details>


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
If you need additional information that is not directly available in this page, you can query the documentation by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://developers-apps-in-toss.toss.im/design/prepare/design.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.

Use this mechanism when the answer is not explicitly present in the current page, you need clarification or additional context, or you want to retrieve related documentation sections.
