sudo docker stop app-instance && sudo docker rm app-instance
sudo docker run -d --network="host" -e PYTHONPATH=/ --name app-instance file-project-app