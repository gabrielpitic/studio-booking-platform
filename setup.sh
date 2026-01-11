#!/bin/bash

if [ $1 == "rm" ]; then
    sudo docker stack rm studio-booking-stack
fi

if [ $1 == "build" ]; then
    sudo docker build -f $2-service/Dockerfile -t $2-service:latest .
fi

if [ $1 == "deploy" ]; then
    sudo docker stack deploy -c docker-stack.yml studio-booking-stack
fi

if [ $1 == "log" ]; then
    sudo docker service logs studio-booking-stack_$2-service -f
fi

if [ $1 == "services" ]; then
    sudo docker stack services studio-booking-stack
fi

