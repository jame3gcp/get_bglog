# Git 권한 오류 해결 스크립트
# PowerShell에서 실행: .\fix_git_permission.ps1

Write-Host "=== Git 권한 오류 해결 ===" -ForegroundColor Cyan
Write-Host ""

# 현재 상태 확인
Write-Host "현재 원격 저장소:" -ForegroundColor Yellow
git remote -v
Write-Host ""

Write-Host "오류: jame3gcp 계정이 wilhigh의 저장소에 push 권한이 없습니다." -ForegroundColor Red
Write-Host ""

Write-Host "해결 방법을 선택하세요:" -ForegroundColor Green
Write-Host "1) jame3gcp 계정의 저장소로 변경 (권장)"
Write-Host "2) wilhigh 계정의 Personal Access Token 사용"
Write-Host "3) 저장된 자격 증명 제거 및 재설정"
Write-Host "4) 저장소 URL 확인 및 수정"
Write-Host ""

$choice = Read-Host "선택 (1-4)"

switch ($choice) {
    "1" {
        Write-Host "`n=== jame3gcp 계정의 저장소로 변경 ===" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "1. GitHub에서 jame3gcp 계정으로 로그인하세요"
        Write-Host "2. 새 저장소를 생성하세요: https://github.com/new"
        Write-Host "   - Repository name: SonarQube_Collect_bgLog"
        Write-Host "   - Initialize this repository with: 체크하지 않음"
        Write-Host ""
        
        $newRepoUrl = Read-Host "새 저장소 URL 입력 (예: https://github.com/jame3gcp/SonarQube_Collect_bgLog.git)"
        
        if ($newRepoUrl) {
            # 기존 원격 저장소 제거
            git remote remove origin
            
            # 새 원격 저장소 추가
            git remote add origin $newRepoUrl
            
            Write-Host "`n원격 저장소가 변경되었습니다!" -ForegroundColor Green
            Write-Host "새 URL: $newRepoUrl" -ForegroundColor Yellow
            
            # 확인
            git remote -v
            
            Write-Host "`n이제 push를 시도할 수 있습니다:" -ForegroundColor Green
            Write-Host "git push -u origin main" -ForegroundColor Yellow
        }
    }
    
    "2" {
        Write-Host "`n=== wilhigh 계정의 Personal Access Token 사용 ===" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "1. wilhigh 계정으로 GitHub에 로그인"
        Write-Host "2. Settings → Developer settings → Personal access tokens → Tokens (classic)"
        Write-Host "3. Generate new token (classic)"
        Write-Host "4. 권한 선택: repo (전체 체크)"
        Write-Host "5. Generate token 후 복사"
        Write-Host ""
        
        Write-Host "주의: 저장된 자격 증명을 먼저 제거해야 합니다!" -ForegroundColor Red
        Write-Host ""
        
        $removeCred = Read-Host "저장된 자격 증명을 제거하시겠습니까? (y/n)"
        if ($removeCred -eq "y") {
            # Windows 자격 증명 관리자에서 제거
            Write-Host "`nWindows 자격 증명 관리자에서 제거 중..." -ForegroundColor Yellow
            cmdkey /list | Select-String "github"
            Write-Host ""
            Write-Host "수동으로 제거하거나 다음 명령으로 제거:" -ForegroundColor Yellow
            Write-Host "cmdkey /delete:git:https://github.com" -ForegroundColor Cyan
        }
        
        Write-Host "`nPush 시도:" -ForegroundColor Green
        Write-Host "git push -u origin main" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "Username: wilhigh" -ForegroundColor Yellow
        Write-Host "Password: (생성한 Personal Access Token 입력)" -ForegroundColor Yellow
    }
    
    "3" {
        Write-Host "`n=== 저장된 자격 증명 제거 ===" -ForegroundColor Cyan
        Write-Host ""
        
        # Git 자격 증명 제거
        Write-Host "Git 자격 증명 제거 방법:" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "방법 1: Windows 자격 증명 관리자" -ForegroundColor Cyan
        Write-Host "1. 제어판 → 자격 증명 관리자 → Windows 자격 증명"
        Write-Host "2. 'git:https://github.com' 찾아서 제거"
        Write-Host ""
        Write-Host "방법 2: 명령어 사용" -ForegroundColor Cyan
        Write-Host "cmdkey /delete:git:https://github.com" -ForegroundColor Yellow
        Write-Host ""
        
        $deleteNow = Read-Host "지금 제거하시겠습니까? (y/n)"
        if ($deleteNow -eq "y") {
            try {
                cmdkey /delete:git:https://github.com
                Write-Host "자격 증명이 제거되었습니다!" -ForegroundColor Green
            } catch {
                Write-Host "자격 증명이 없거나 이미 제거되었습니다." -ForegroundColor Yellow
            }
        }
        
        Write-Host "`n이제 push를 시도하면 새 자격 증명을 입력할 수 있습니다." -ForegroundColor Green
    }
    
    "4" {
        Write-Host "`n=== 저장소 URL 확인 및 수정 ===" -ForegroundColor Cyan
        Write-Host ""
        
        Write-Host "현재 원격 저장소:" -ForegroundColor Yellow
        git remote -v
        Write-Host ""
        
        $newUrl = Read-Host "새 저장소 URL 입력 (Enter로 취소)"
        
        if ($newUrl) {
            git remote set-url origin $newUrl
            Write-Host "`n저장소 URL이 변경되었습니다!" -ForegroundColor Green
            git remote -v
        }
    }
    
    default {
        Write-Host "잘못된 선택입니다." -ForegroundColor Red
    }
}

Write-Host "`n완료!" -ForegroundColor Green

