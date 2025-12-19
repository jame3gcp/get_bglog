# SonarQube for IDE 연결 가이드

내부 자체 운영 SonarQube 서버에 IDE를 연결하는 방법입니다.

## 현재 프로젝트 SonarQube 서버 정보

```
URL: http://174.100.29.236:9050/sonarqube
```

## 1. VS Code (Visual Studio Code)

### 1.1 SonarLint 확장 설치

1. VS Code를 엽니다
2. 확장(Extensions) 탭으로 이동 (Ctrl+Shift+X)
3. "SonarLint" 검색
4. "SonarLint" (SonarSource 공식) 설치

### 1.2 SonarQube 서버 연결

1. VS Code 설정 열기 (Ctrl+,)
2. 검색창에 "sonarlint" 입력
3. **SonarLint: Connected Mode** 섹션에서:
   - **SonarLint > Connected Mode: Servers** 클릭
   - "Edit in settings.json" 클릭
4. `settings.json`에 다음 추가:

```json
{
  "sonarlint.connectedMode.servers": [
    {
      "serverId": "sonarqube-internal",
      "serverUrl": "http://174.100.29.236:9050/sonarqube",
      "token": "YOUR_TOKEN_HERE"
    }
  ]
}
```

### 1.3 토큰 생성 방법

1. SonarQube 웹 인터페이스 접속: `http://174.100.29.236:9050/sonarqube`
2. 로그인 (현재 프로젝트 사용자: `test`)
3. 우측 상단 프로필 아이콘 클릭 → **My Account**
4. **Security** 탭 선택
5. **Generate Tokens** 섹션에서:
   - Token name: `vscode-sonarlint` (원하는 이름)
   - Type: `User Token` 또는 `Project Analysis Token`
   - **Generate** 클릭
6. 생성된 토큰을 복사 (한 번만 표시됨!)
7. `settings.json`의 `"token"` 필드에 붙여넣기

### 1.4 프로젝트 바인딩

1. VS Code에서 프로젝트 폴더 열기
2. 명령 팔레트 열기 (Ctrl+Shift+P)
3. "SonarLint: Bind to SonarQube Server" 입력
4. 서버 선택: `sonarqube-internal`
5. 프로젝트 키 입력 (SonarQube에서 확인)

## 2. IntelliJ IDEA / PyCharm

### 2.1 SonarLint 플러그인 설치

1. **File** → **Settings** (또는 Ctrl+Alt+S)
2. **Plugins** 선택
3. "SonarLint" 검색
4. **SonarLint** (SonarSource) 설치
5. IDE 재시작

### 2.2 SonarQube 서버 연결

1. **File** → **Settings** → **Tools** → **SonarLint** → **SonarQube Connections**
2. **+** 버튼 클릭
3. 다음 정보 입력:
   - **Server URL**: `http://174.100.29.236:9050/sonarqube`
   - **Token**: SonarQube에서 생성한 토큰
4. **Test Connection** 클릭하여 연결 확인
5. **OK** 클릭

### 2.3 프로젝트 바인딩

1. **File** → **Settings** → **Tools** → **SonarLint** → **Project Settings**
2. **Bind to SonarQube** 체크
3. **SonarQube connection**: 위에서 생성한 연결 선택
4. **Project key**: SonarQube 프로젝트 키 입력
5. **Apply** → **OK**

## 3. Eclipse

### 3.1 SonarLint 플러그인 설치

1. **Help** → **Eclipse Marketplace**
2. "SonarLint" 검색
3. **SonarLint for Eclipse** 설치
4. Eclipse 재시작

### 3.2 SonarQube 서버 연결

1. **Window** → **Preferences** → **SonarLint** → **SonarQube Connections**
2. **Add** 버튼 클릭
3. 다음 정보 입력:
   - **Label**: `SonarQube Internal`
   - **Server URL**: `http://174.100.29.236:9050/sonarqube`
   - **Token**: SonarQube에서 생성한 토큰
4. **Test Connection** 클릭
5. **OK** 클릭

### 3.3 프로젝트 바인딩

1. 프로젝트 우클릭 → **Properties** → **SonarLint**
2. **Enable SonarLint** 체크
3. **Bind to SonarQube** 체크
4. **Connection**: 위에서 생성한 연결 선택
5. **Project key**: SonarQube 프로젝트 키 입력
6. **Apply and Close**

## 4. SonarQube 프로젝트 키 확인 방법

### 방법 1: 웹 인터페이스에서 확인

1. SonarQube 웹 인터페이스 접속
2. **Projects** 메뉴 클릭
3. 프로젝트 선택
4. 프로젝트 이름 옆 **Project Information** 아이콘 클릭
5. **Key** 필드 확인

### 방법 2: 프로젝트 설정 파일에서 확인

프로젝트 루트에 `sonar-project.properties` 파일이 있다면:

```properties
sonar.projectKey=your-project-key
```

## 5. 인증 문제 해결

### 토큰 생성 권한이 없는 경우

1. SonarQube 관리자에게 토큰 생성 권한 요청
2. 또는 사용자 계정에 **Execute Analysis** 권한 요청

### 연결 실패 시 확인 사항

1. **네트워크 연결 확인**
   ```bash
   # Windows PowerShell
   Test-NetConnection -ComputerName 174.100.29.236 -Port 9050
   
   # Linux/Mac
   curl http://174.100.29.236:9050/sonarqube/api/system/status
   ```

2. **방화벽 설정 확인**
   - 내부 서버이므로 회사 방화벽에서 포트 9050 허용 확인

3. **토큰 유효성 확인**
   - SonarQube 웹에서 토큰이 활성화되어 있는지 확인
   - 토큰이 만료되지 않았는지 확인

4. **SSL/HTTPS 설정**
   - 현재는 HTTP 사용 중
   - HTTPS로 변경된 경우 URL을 `https://`로 변경

## 6. 자동 분석 설정

### VS Code

1. **Settings** → **SonarLint** → **Analysis** → **Automatic Analysis** 활성화
2. 파일 저장 시 자동 분석

### IntelliJ IDEA

1. **Settings** → **Tools** → **SonarLint** → **Automatic Trigger**
2. **On Save**, **On Type** 등 선택

## 7. 프로젝트별 설정 파일 (선택사항)

프로젝트 루트에 `.sonarlint/sonarlint.json` 파일 생성:

```json
{
  "sonarQubeConnectionId": "sonarqube-internal",
  "projectKey": "your-project-key"
}
```

## 8. 참고 사항

- **토큰 보안**: 토큰은 절대 공개 저장소에 커밋하지 마세요
- **환경 변수 사용**: 토큰을 환경 변수로 관리하는 것을 권장합니다
- **프로젝트 키**: 각 프로젝트마다 고유한 키가 필요합니다
- **실시간 분석**: SonarLint는 코드 작성 중 실시간으로 문제를 감지합니다

## 9. 현재 프로젝트에 SonarLint 적용

현재 프로젝트(`sonarqube_collect_log`)에 SonarLint를 적용하려면:

1. 위의 방법 중 하나로 SonarQube 서버 연결
2. SonarQube에서 프로젝트 생성 (또는 기존 프로젝트 사용)
3. 프로젝트 키를 IDE에 바인딩
4. 코드 작성 시 자동으로 품질 검사 수행

## 문제 해결

연결에 문제가 있으면:
1. SonarQube 서버 로그 확인
2. IDE 콘솔 로그 확인
3. 네트워크 관리자에게 문의

