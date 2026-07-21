# Kubernetes Production Architecture & CI/CD Pipeline

This guide outlines the production deployment topology and continuous delivery suggestions for **Bharat Tourism AI**.

## Kubernetes Architecture Diagram

```mermaid
graph TD
    Client[Internet Tourists] -->|HTTP / HTTPS Port 80/443| Service[LoadBalancer Service]
    Service -->|Routing Port 5000| Pod1[Pod Replica 1: Flask + Gunicorn]
    Service -->|Routing Port 5000| Pod2[Pod Replica 2: Flask + Gunicorn]
    Service -->|Routing Port 5000| Pod3[Pod Replica 3: Flask + Gunicorn]
    
    subgraph Pods [Bharat Tourism Pods]
        Pod1
        Pod2
        Pod3
    end

    Secret[Kubernetes Secrets] -.->|Injects OPENAI_API_KEY & SECRET_KEY| Pods
    PV[Persistent Volume Claim] ===|Mounts SQLite instance/| Pods
```

## Architectural Components

1. **LoadBalancer Service**:
   Acts as the public entrypoint (`bharat-tourism-service`), distributing incoming web traffic across three active pod replicas to guarantee high availability and fault tolerance.
2. **Pod Scaling**:
   Deploys three replicas running Gunicorn. Resource requests and limits are configured (512Mi memory request, 1Gi memory limit) to allow Kubernetes HPA (Horizontal Pod Autoscaler) to scale replicas based on CPU utilization.
3. **Secrets Management**:
   Env variables `SECRET_KEY` and `OPENAI_API_KEY` are mounted via a secure Kubernetes Secret object (`bharat-tourism-secrets`), ensuring api credentials are not stored in raw config repositories.
4. **Persistent Volume Claim**:
   To prevent SQLite data loss across pod restarts, a PersistentVolumeClaim mounts the SQLite instance database directory dynamically. For fully stateless architectures, the DB connection string in `config.py` can be pointed to a managed PostgreSQL cluster (e.g. AWS RDS or Cloud SQL).

---

## Enterprise CI/CD Pipeline Suggestions

Below is a proposed workflow using **GitHub Actions** to automate linting, Pytest test suites, ML evaluation checks, and Docker container delivery:

### CI Workflow (`.github/workflows/ci.yml`)

1. **Lint & Format Check**:
   Runs `flake8` or `black` on code repository commits.
2. **Automated Testing**:
   Installs virtual environment packages and executes test runner suites.
3. **ML Training Validation**:
   Verifies that the `trainer.py` runs successfully, asserts validation accuracy limits on Scikit-Learn models, and saves evaluation logs.
4. **Multi-stage Docker Build**:
   Compiles and tags the Docker image: `docker build -t bharattourism/app:${{ github.sha }} .`

### CD Workflow (`.github/workflows/cd.yml`)

1. **Docker Push**:
   Pushes the built image to Docker Hub or Google Container Registry (GCR).
2. **Kubernetes Rollout**:
   Updates the Kubernetes cluster deployment using:
   ```bash
   kubectl set image deployment/bharat-tourism-deployment bharat-tourism-app=bharattourism/app:${{ github.sha }}
   kubectl rollout status deployment/bharat-tourism-deployment
   ```
   Ensures zero-downtime rolling updates.
