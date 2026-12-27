from imwm.envs import DelayedQualityEnvironment

def main():
    env = DelayedQualityEnvironment(delay=2, episode_length=4, seed=7)
    env.reset()
    for action in ([0.65, 0], [0.4, 1], [0.65, 0], [0.5, 1]):
        result = env.step(action)
        print(result.state, result.reward, result.info, "done=", result.done)


if __name__ == "__main__":
    main()
