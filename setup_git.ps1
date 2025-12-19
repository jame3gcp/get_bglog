# Git 저장소 설정 스크립트
# PowerShell에서 실행: .\setup_git.ps1

Write-Host "=== Git 저장소 설정 ===" -ForegroundColor Cyan

# 1. 현재 상태 확인
Write-Host "`n1. 현재 Git 상태 확인..." -ForegroundColor Yellow
git status
Write-Host ""

# 2. 원격 저장소 확인
Write-Host "2. 원격 저장소 확인..." -ForegroundColor Yellow
git remote -v
Write-Host ""

# 3. 사용자 선택
Write-Host "다음 중 선택하세요:" -ForegroundColor Green
Write-Host "1) GitHub에 새 저장소 생성 후 연결"
Write-Host "2) 기존 저장소 URL 변경"
Write-Host "3) 인증 설정 확인"
Write-Host "4) 파일 추가 및 커밋 후 Push"
Write-Host ""

$choice = Read-Host "선택 (1-4)"

switch ($choice) {
    "1" {
        Write-Host "`n=== 새 저장소 생성 ===" -ForegroundColor Cyan
        Write-Host "1. GitHub 웹사이트에서 저장소를 먼저 생성하세요:"
        Write-Host "   https://github.com/new" -ForegroundColor Yellow
        Write-Host "2. 저장소 이름: SonarQube_Collect_bgLog (또는 원하는 이름)"
        Write-Host "3. 저장소 생성 후 Enter를 누르세요..."
        Read-Host
        
        $repoUrl = Read-Host "저장소 URL 입력 (예: https://github.com/wilhigh/SonarQube_Collect_bgLog.git)"
        
        # 기존 원격 저장소 제거
        git remote remove origin 2>$null
        
        # 새 원격 저장소 추가
        git remote add origin $repoUrl
        
        Write-Host "원격 저장소가 설정되었습니다: $repoUrl" -ForegroundColor Green
    }
    
    "2" {
        Write-Host "`n=== 원격 저장소 URL 변경 ===" -ForegroundColor Cyan
        $newUrl = Read-Host "새 저장소 URL 입력"
        
        git remote set-url origin $newUrl
        
        Write-Host "원격 저장소 URL이 변경되었습니다: $newUrl" -ForegroundColor Green
        git remote -v
    }
    
    "3" {
        Write-Host "`n=== 인증 설정 ===" -ForegroundColor Cyan
        Write-Host "GitHub 인증 방법:" -ForegroundColor Yellow
        Write-Host "1. Personal Access Token 사용 (HTTPS)"
        Write-Host "   - GitHub → Settings → Developer settings → Personal access tokens"
        Write-Host "   - Generate new token (classic)"
        Write-Host "   - 'repo' 권한 선택"
        Write-Host ""
        Write-Host "2. SSH 키 사용 (권장)"
        Write-Host "   - ssh-keygen -t ed25519 -C 'your_email@example.com'"
        Write-Host "   - GitHub → Settings → SSH and GPG keys → New SSH key"
        Write-Host ""
        
        $useSSH = Read-Host "SSH 사용하시겠습니까? (y/n)"
        if ($useSSH -eq "y") {
            $sshUrl = git remote get-url origin
            $sshUrl = $sshUrl -replace "https://github.com/", "git@github.com:"
            $sshUrl = $sshUrl -replace "\.git$", ".git"
            git remote set-url origin $sshUrl
            Write-Host "SSH URL로 변경되었습니다: $sshUrl" -ForegroundColor Green
        }
    }
    
    "4" {
        Write-Host "`n=== 파일 추가 및 커밋 ===" -ForegroundColor Cyan
        
        # .gitignore 확인
        if (Test-Path ".gitignore") {
            Write-Host ".gitignore 파일 확인됨" -ForegroundColor Green
        } else {
            Write-Host ".gitignore 파일이 없습니다!" -ForegroundColor Red
        }
        
        # 파일 추가
        Write-Host "`n파일 추가 중..." -ForegroundColor Yellow
        git add .
        
        # 커밋 메시지
        $commitMsg = Read-Host "커밋 메시지 입력 (기본: Initial commit)"
        if ([string]::IsNullOrWhiteSpace($commitMsg)) {
            $commitMsg = "Initial commit: SonarQube Background Tasks Collector"
        }
        
        git commit -m $commitMsg
        
        Write-Host "`n커밋 완료!" -ForegroundColor Green
        
        # Push 여부 확인
        $push = Read-Host "`nPush 하시겠습니까? (y/n)"
        if ($push -eq "y") {
            Write-Host "Push 중..." -ForegroundColor Yellow
            git push -u origin main
            
            if ($LASTEXITCODE -eq 0) {
                Write-Host "Push 성공!" -ForegroundColor Green
            } else {
                Write-Host "Push 실패! 인증 문제일 수 있습니다." -ForegroundColor Red
                Write-Host "Personal Access Token을 사용하거나 SSH를 설정하세요." -ForegroundColor Yellow
            }
        }
    }
    
    default {
        Write-Host "잘못된 선택입니다." -ForegroundColor Red
    }
}

Write-Host "`n완료!" -ForegroundColor Green

