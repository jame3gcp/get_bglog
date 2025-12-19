# Git 저장소 설정 가이드

## 현재 오류 상황

### 오류 1: Repository not found
```
remote: Repository not found.
fatal: repository 'https://github.com/wilhigh/SonarQube_Collect_bgLog.git/' not found
```

### 오류 2: Permission denied (403)
```
remote: Permission to wilhigh/SonarQube_Collect_bgLog.git denied to jame3gcp.
fatal: unable to access 'https://github.com/wilhigh/SonarQube_Collect_bgLog.git/': The requested URL returned error: 403
```

## 원인 분석

### 오류 1 원인
1. **저장소가 존재하지 않음**: GitHub에 해당 저장소가 생성되지 않았을 수 있습니다
2. **인증 문제**: Private 저장소이거나 권한이 없을 수 있습니다
3. **저장소 이름 오류**: 저장소 이름이 잘못되었을 수 있습니다

### 오류 2 원인 (현재 상황)
1. **계정 불일치**: 현재 로그인된 계정(`jame3gcp`)이 저장소 소유자(`wilhigh`)와 다름
2. **권한 없음**: `jame3gcp` 계정이 `wilhigh`의 저장소에 push 권한이 없음
3. **잘못된 인증 정보**: 저장된 자격 증명이 잘못되었거나 만료됨

## 해결 방법

### 방법 1: GitHub에 저장소 생성 후 Push

#### 1.1 GitHub에서 저장소 생성

1. GitHub 웹사이트 접속: https://github.com
2. 로그인
3. 우측 상단 **+** 버튼 → **New repository** 클릭
4. 저장소 정보 입력:
   - **Repository name**: `SonarQube_Collect_bgLog` (또는 원하는 이름)
   - **Description**: "SonarQube Background Tasks Collector"
   - **Visibility**: Public 또는 Private 선택
   - **Initialize this repository with**: 체크하지 않음 (기존 프로젝트이므로)
5. **Create repository** 클릭

#### 1.2 로컬 저장소와 연결

```powershell
# 현재 원격 저장소 확인
git remote -v

# 기존 원격 저장소 제거 (필요한 경우)
git remote remove origin

# 새 저장소 URL로 설정
git remote add origin https://github.com/wilhigh/SonarQube_Collect_bgLog.git

# 또는 SSH 사용 (권장)
git remote add origin git@github.com:wilhigh/SonarQube_Collect_bgLog.git
```

#### 1.3 인증 설정

**HTTPS 사용 시 (Personal Access Token 필요)**

1. GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. **Generate new token (classic)** 클릭
3. 권한 선택:
   - `repo` (전체 저장소 권한)
4. 토큰 생성 후 복사
5. Push 시 사용자명과 비밀번호 대신:
   - Username: GitHub 사용자명
   - Password: 생성한 토큰

**SSH 사용 시 (권장)**

```powershell
# SSH 키 생성 (이미 있으면 생략)
ssh-keygen -t ed25519 -C "your_email@example.com"

# SSH 키를 GitHub에 등록
# 1. 공개 키 복사
cat ~/.ssh/id_ed25519.pub

# 2. GitHub → Settings → SSH and GPG keys → New SSH key
# 3. 복사한 키 붙여넣기
```

### 방법 2: 기존 저장소 URL 확인 및 수정

저장소가 이미 존재하는 경우:

```powershell
# 저장소 URL 확인
git remote -v

# URL 수정 (필요한 경우)
git remote set-url origin https://github.com/wilhigh/SonarQube_Collect_bgLog.git

# 또는 SSH로 변경
git remote set-url origin git@github.com:wilhigh/SonarQube_Collect_bgLog.git
```

### 방법 3: 인증 정보 캐시 설정

**Windows Credential Manager 사용**

```powershell
# Git Credential Manager 설정
git config --global credential.helper manager-core

# 또는 Windows Credential Manager 직접 사용
# 제어판 → 자격 증명 관리자 → Windows 자격 증명
```

**토큰을 URL에 포함 (임시 방법, 보안상 권장하지 않음)**

```powershell
git remote set-url origin https://YOUR_TOKEN@github.com/wilhigh/SonarQube_Collect_bgLog.git
```

## Push 실행 단계

### 1. 파일 추가 및 커밋

```powershell
# 모든 파일 추가
git add .

# 또는 특정 파일만 추가
git add src/ config/ docs/ .gitignore requirements.txt

# 커밋
git commit -m "Initial commit: SonarQube Background Tasks Collector"
```

### 2. Push 실행

```powershell
# 첫 Push
git push -u origin main

# 이후 Push
git push
```

## 문제 해결

### 오류: "Authentication failed"

**해결 방법:**
1. Personal Access Token 사용 (비밀번호 대신)
2. SSH 키 사용
3. Git Credential Manager 재설정

```powershell
# 자격 증명 제거 후 재입력
git credential-manager-core erase
# 또는
git credential reject https://github.com
```

### 오류: "Permission denied"

**해결 방법:**
1. 저장소 소유권 확인
2. Collaborator 권한 확인
3. Organization 저장소인 경우 권한 확인

### 오류: "Branch 'main' does not exist"

**해결 방법:**

```powershell
# 현재 브랜치 확인
git branch

# main 브랜치가 없으면 생성
git checkout -b main

# 또는 master 브랜치 사용
git push -u origin master
```

## 현재 프로젝트 상태 확인

```powershell
# Git 상태 확인
git status

# 원격 저장소 확인
git remote -v

# 브랜치 확인
git branch -a

# 커밋 히스토리 확인
git log --oneline
```

## 권장 설정

### Git 사용자 정보 설정

```powershell
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"
```

### 기본 브랜치 이름 설정

```powershell
git config --global init.defaultBranch main
```

### 자동 줄바꿈 설정 (Windows)

```powershell
git config --global core.autocrlf true
```

## 보안 주의사항

1. **토큰 보안**: Personal Access Token은 절대 공개하지 마세요
2. **.gitignore 확인**: 민감한 정보가 커밋되지 않도록 확인
3. **환경 변수**: 자격 증명은 환경 변수로 관리 권장

## 현재 프로젝트 .gitignore 확인

현재 `.gitignore`에 다음이 포함되어 있는지 확인:
- `config/config.yaml` (자격 증명 포함 가능)
- `logs/`
- `data/`
- `__pycache__/`
- `.venv/`

## 다음 단계

1. GitHub에 저장소 생성
2. 인증 설정 (Token 또는 SSH)
3. 파일 추가 및 커밋
4. Push 실행

