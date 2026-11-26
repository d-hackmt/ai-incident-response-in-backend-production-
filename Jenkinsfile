// CI/CD: test -> build -> deploy -> LLM eval gate -> (rollback on failure)
pipeline {
  agent any
  environment {
    IMAGE_TAG      = "build-${BUILD_NUMBER}"
    LAST_GOOD      = "/var/jenkins_home/last_good_tag"
    AGENT_URL      = "http://host.docker.internal:8000"
    JUDGE_BASE_URL = "http://host.docker.internal:8081/v1"
    UV_CACHE_DIR   = "/var/jenkins_home/.uv-cache"
    DEEPEVAL_TELEMETRY_OPT_OUT = "YES"
  }

  stages {
    stage('Lint & unit tests') {
      steps {
        sh 'uv sync --frozen'
        sh 'uv run ruff check .'
        sh 'uv run pytest tests -q'
      }
    }
    stage('Build images') {
      steps { sh 'docker compose build' }
    }
    stage('Ensure ChaiCart is running') {
      steps { sh 'docker compose -f shop/docker-compose.yml up -d --build --wait' }
    }
    stage('Deploy') {
      steps { sh 'docker compose up -d --wait --wait-timeout 180' }
    }
    stage('LLM eval gate') {
      steps { sh 'uv run pytest evals -q -p no:cacheprovider' }
    }
  }

  post {
    success {
      sh 'echo $IMAGE_TAG > $LAST_GOOD'
      echo "Released ${IMAGE_TAG}"
    }
    failure {
      // Evals or deploy failed: put the last good version back in production.
      sh '''
        if [ -f "$LAST_GOOD" ]; then
          IMAGE_TAG=$(cat "$LAST_GOOD") docker compose up -d --wait --wait-timeout 180
          echo "Rolled back to $(cat "$LAST_GOOD")"
        fi
      '''
    }
  }
}
