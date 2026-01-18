#!/bin/bash

if [ $1 == "rm" ]; then
    docker stack rm studio-booking-stack
fi

if [ $1 == "build" ]; then
    if [ $2 == "all" ]; then
        docker build -f studio-service/Dockerfile -t studio-service:latest .
        docker build -f booking-service/Dockerfile -t booking-service:latest .
        docker build -f search-service/Dockerfile -t search-service:latest .
        exit 0
    fi
    docker build -f $2-service/Dockerfile -t $2-service:latest .
fi

if [ $1 == "deploy" ]; then
    docker stack deploy -c docker-stack.yml studio-booking-stack
fi

if [ $1 == "log" ]; then
    docker service logs studio-booking-stack_$2 -f
fi

if [ $1 == "services" ]; then
    docker stack services studio-booking-stack
fi

